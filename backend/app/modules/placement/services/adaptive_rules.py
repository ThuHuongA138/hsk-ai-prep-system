"""Các hàm thuần (Pure Functions) cho thuật toán Đánh giá trình độ đầu vào thích ứng 10 câu.

- Vai trò: Quyết định cấp HSK cần thăm dò cho từng vị trí câu (1..10), thứ tự cấp dự phòng khi thiếu câu
  và ước lượng cấp HSK bắt đầu đề xuất từ kết quả làm bài.
- Nguyên tắc đo (chốt với chủ dự án): KHÔNG dùng câu trắc nghiệm, vì chọn 1 trong 4 có sàn đoán mò 25%
  và chỉ đo khả năng nhận ra. Mọi câu đều bắt học viên tự tạo câu trả lời:
  * `dien_chu` (Từ vựng): gõ nghĩa tiếng Việt, chấm bằng danh sách biến thể đã duyệt -> tất định.
  * `dich_cau` (Đọc/Nghe/Viết): gõ nghĩa câu bằng tiếng Việt, chấm 3 lớp (biến thể -> AI 2 lần -> lưới từ khoá).
  * `sap_xep` (Viết): sắp xếp từ thành câu -> tất định, đóng vai trò điểm neo kiểm tra AI có trôi hay không.
- Đặc điểm thiết kế: KHÔNG truy cập CSDL, KHÔNG gọi AI, đầu vào -> đầu ra hoàn toàn tất định (deterministic),
  nên chạy được kiểm thử vét cạn mọi tổ hợp rẽ nhánh (AT46).
"""
from typing import Literal

ActionState = Literal["chua_thao_tac", "da_tra_loi", "bo_qua", "loi_ky_thuat"]

# Cấu trúc 10 câu đánh giá đầu vào (bản 10 câu, thay bản 8 câu trắc nghiệm):
# Bậc thang Từ vựng (1 -> 2 -> 3), bậc thang Đọc (4 -> 5 -> 6), cặp Nghe (7 -> 8), Viết (9 dịch câu, 10 sắp xếp).
# "pair_first" = câu đầu của cặp; "ladder_prev" = câu liền trước của bậc thang 3 bước.
TOTAL_QUESTIONS = 10

SLOT_SPEC: dict[int, dict] = {
    1: {"ky_nang": "tu_vung", "dang": ("dien_chu",), "pair_first": None, "ladder_prev": None, "require_audio": False},
    2: {"ky_nang": "tu_vung", "dang": ("dien_chu",), "pair_first": 1, "ladder_prev": None, "require_audio": False},
    3: {"ky_nang": "tu_vung", "dang": ("dien_chu",), "pair_first": None, "ladder_prev": 2, "require_audio": False},
    4: {"ky_nang": "doc", "dang": ("dich_cau",), "pair_first": None, "ladder_prev": None, "require_audio": False},
    5: {"ky_nang": "doc", "dang": ("dich_cau",), "pair_first": 4, "ladder_prev": None, "require_audio": False},
    6: {"ky_nang": "doc", "dang": ("dich_cau",), "pair_first": None, "ladder_prev": 5, "require_audio": False},
    7: {"ky_nang": "nghe", "dang": ("dich_cau",), "pair_first": None, "ladder_prev": None, "require_audio": True},
    8: {"ky_nang": "nghe", "dang": ("dich_cau",), "pair_first": 7, "ladder_prev": None, "require_audio": True},
    9: {"ky_nang": "viet", "dang": ("dich_cau",), "pair_first": None, "ladder_prev": None, "require_audio": False},
    10: {"ky_nang": "viet", "dang": ("sap_xep",), "pair_first": None, "ladder_prev": None, "require_audio": False},
}


def next_pair_target_order(
    first_action: ActionState,
    first_correct: bool | None,
    current_target_order: int = 2,
    actual_order: int | None = None,
) -> int:
    """Tính cấp HSK mục tiêu (1..4) cho câu kế tiếp trong bậc thang (1->2->3), (4->5->6), (7->8).

    - Câu liền trước gặp 'loi_ky_thuat': giữ nguyên cấp đang thăm dò (mặc định HSK 2).
    - Câu liền trước trả lời đúng ('da_tra_loi' và first_correct=True): lên một cấp so với cấp THỰC TẾ
      của câu vừa làm (ví dụ HSK 2 -> HSK 3).
    - Câu liền trước làm sai hoặc chủ động 'bo_qua': lùi một cấp so với cấp THỰC TẾ (ví dụ HSK 2 -> HSK 1).
    - `actual_order` là cấp thực tế của câu liền trước (đọc từ `cap_do_id` của câu hỏi). Khi ngân hàng
      thiếu câu ở cấp thăm dò phải dùng cấp dự phòng, nhánh rẽ bám theo cấp thực tế để không đánh giá
      vống/hạ oan: ví dụ câu HSK 1 làm đúng chỉ lên HSK 2 (không nhảy thẳng HSK 3). Bỏ trống tham số
      này thì dùng `current_target_order` như hành vi cũ.
    """
    # Lỗi kỹ thuật, hoặc câu tự luận chấm sơ bộ (không AI) chưa kết luận được (first_correct=None):
    # giữ nguyên cấp, không coi là sai để không đẩy học viên xuống cấp oan
    if first_action == "loi_ky_thuat" or (first_action == "da_tra_loi" and first_correct is None):
        return max(1, min(4, int(current_target_order)))
    base = max(1, min(4, int(actual_order if actual_order is not None else current_target_order)))
    if first_action == "da_tra_loi" and first_correct is True:
        return min(4, base + 1)
    return max(1, base - 1)


def writing_target_order(outcomes: list[dict]) -> int:
    """Tính cấp HSK mục tiêu (1..4) cho Câu 9 (Dịch câu) và Câu 10 (Sắp xếp từ) dựa trên 3 câu Từ vựng.

    Mỗi phần tử trong `outcomes` có dạng:
      {"trang_thai_thao_tac": str, "dung": bool, "cap_thuc_te_thu_tu": int}
    Câu gặp 'loi_ky_thuat' hoặc 'bo_qua' được xem là chưa có bằng chứng đúng ở vị trí đó.
    """
    high_correct = 0
    hsk2_correct = 0
    for item in outcomes:
        if item.get("trang_thai_thao_tac") != "da_tra_loi" or not item.get("dung"):
            continue
        actual_order = int(item.get("cap_thuc_te_thu_tu") or 1)
        if actual_order >= 3:
            high_correct += 1
        elif actual_order == 2:
            hsk2_correct += 1

    if high_correct >= 2:
        return 4
    if high_correct == 1:
        return 3
    if hsk2_correct >= 1:
        return 2
    return 1


def compute_slot_target_order(slot_pos: int, prior_outcomes: dict[int, dict]) -> int:
    """Xác định cấp HSK mục tiêu (thu_tu 1..4) cho vị trí câu `slot_pos` (1..10) dựa vào các câu trước đó."""
    spec = SLOT_SPEC.get(slot_pos)
    if spec is None:
        raise ValueError(f"Vị trí câu đánh giá đầu vào không hợp lệ: {slot_pos}")

    first_pos = spec.get("pair_first") or spec.get("ladder_prev")
    if first_pos:
        first = prior_outcomes.get(int(first_pos), {})
        actual = first.get("cap_thuc_te_thu_tu")
        return next_pair_target_order(
            first.get("trang_thai_thao_tac", "bo_qua"),
            first.get("dung"),
            int(first.get("cap_muc_tieu_thu_tu") or 2),
            int(actual) if actual else None,
        )

    if slot_pos == 9:
        # Chỉ dùng 3 câu Từ vựng vì chúng đã chấm máy xong ngay; câu Đọc/Nghe chưa có điểm ở thời điểm này
        return writing_target_order([prior_outcomes[i] for i in range(1, 4) if i in prior_outcomes])
    if slot_pos == 10:
        # Sắp xếp từ ở cùng cấp với câu dịch ngay trước để so sánh trực tiếp hai dạng Viết
        return max(1, min(4, int(prior_outcomes.get(9, {}).get("cap_muc_tieu_thu_tu") or 1)))
    return 2


def fallback_level_orders(target_order: int, max_order: int = 4) -> list[int]:
    """Trả về thứ tự cấp HSK (1..max_order) cần thử khi ngân hàng thiếu câu ở cấp `target_order`.

    Ưu tiên chính cấp `target_order`, sau đó xét khoảng cách tăng dần:
    cấp liền dưới trước (`target - d`), cấp liền trên sau (`target + d`).
    Ví dụ target=2 -> [2, 1, 3, 4]; target=3 -> [3, 2, 4, 1].
    """
    result: list[int] = []
    if 1 <= target_order <= max_order:
        result.append(target_order)
    for delta in range(1, max_order):
        lower = target_order - delta
        if 1 <= lower <= max_order and lower not in result:
            result.append(lower)
        higher = target_order + delta
        if 1 <= higher <= max_order and higher not in result:
            result.append(higher)
    return result


def propose_starting_level_order(outcomes: list[dict]) -> int:
    """Tính cấp HSK bắt đầu đề xuất (1..4) từ kết quả 10 câu theo luật CỐ ĐỊNH.

    Luật đã chốt với chủ dự án (AI không được tham gia quyết định cấp):
    - HSK 4: hiểu >= 2 câu cấp HSK 4 VÀ hiểu >= 3 câu từ HSK 3 trở lên.
    - HSK 3: hiểu >= 3 câu từ HSK 3 trở lên.
    - HSK 2: hiểu >= 3 câu từ HSK 2 trở lên.
    - Còn lại: HSK 1.

    "Hiểu" = đã trả lời và được chấm đúng. Câu 'bo_qua' không tính là hiểu; câu 'loi_ky_thuat' bị loại
    hoàn toàn (lỗi hệ thống không được phạt học viên).
    """
    right_by_level = {1: 0, 2: 0, 3: 0, 4: 0}
    for o in outcomes:
        if o.get("trang_thai_thao_tac") != "da_tra_loi" or not o.get("dung"):
            continue
        lv = max(1, min(4, int(o.get("cap_thuc_te_thu_tu") or 1)))
        right_by_level[lv] += 1

    high_right = right_by_level[3] + right_by_level[4]
    mid_or_high_right = right_by_level[2] + high_right
    if right_by_level[4] >= 2 and high_right >= 3:
        return 4
    if high_right >= 3:
        return 3
    if mid_or_high_right >= 3:
        return 2
    return 1


def skill_reached_levels(outcomes: list[dict]) -> dict[str, int]:
    """Cấp cao nhất (1..4) làm đúng ở từng kỹ năng; 0 = có làm nhưng chưa đúng câu nào.

    Kỹ năng chỉ có câu 'loi_ky_thuat' không xuất hiện trong kết quả (không có dữ liệu).
    Bài ôn cho kỹ năng yếu lấy ở cấp max(1, cấp này) để vừa sức, không lấy theo cấp chung.
    """
    best: dict[str, int] = {}
    for o in outcomes:
        kn = o.get("ky_nang")
        if not kn or o.get("trang_thai_thao_tac") == "loi_ky_thuat":
            continue
        reached = int(o.get("cap_thuc_te_thu_tu") or 1) if (o.get("trang_thai_thao_tac") == "da_tra_loi" and o.get("dung")) else 0
        best[kn] = max(best.get(kn, 0), reached)
    return best


def weak_skills_by_level(outcomes: list[dict], proposed_order: int) -> list[str]:
    """Kỹ năng yếu = kỹ năng có cấp cao nhất làm đúng THẤP HƠN cấp được xếp (luật cố định, AI không tham gia).

    Bậc thang cố ý đẩy học viên tới cấp bắt đầu sai, nên kỹ năng nào cũng có câu sai; so cấp đạt giữa
    các kỹ năng mới là tín hiệu tin cậy (vd xếp HSK 3, Nghe chỉ đúng tới HSK 2 -> Nghe yếu).
    Mỗi phần tử: {"ky_nang", "trang_thai_thao_tac", "dung", "cap_thuc_te_thu_tu"}. Kỹ năng chỉ có câu
    'loi_ky_thuat' không có dữ liệu nên không bị coi là yếu. Trả theo thứ tự cấp đạt tăng dần (yếu nhất trước).
    """
    best = skill_reached_levels(outcomes)
    weak = [kn for kn, lv in best.items() if lv < int(proposed_order)]
    return sorted(weak, key=lambda kn: best[kn])
