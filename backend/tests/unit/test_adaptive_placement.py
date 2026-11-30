"""Kiểm thử đơn vị cho thuật toán Đánh giá đầu vào thích ứng 10 câu (AT46, AT47) và quy tắc audio.

- Chạy độc lập không cần CSDL vì `adaptive_rules.py` và `resolve_audio_verified_flag` là hàm thuần.
- Vét cạn 4^6 = 4.096 tổ hợp trạng thái của 6 câu đầu (Đúng, Sai, Bỏ qua, Lỗi kỹ thuật),
  sau đó suy tiếp câu 7–10 để kiểm tra mọi nhánh đều hợp lệ và tất định.
- Bất biến quan trọng: KHÔNG còn câu trắc nghiệm trong khảo sát (mọi câu phải tự tạo câu trả lời).
"""
import itertools
import unittest
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from app.modules.placement.services.adaptive_rules import (
    SLOT_SPEC,
    TOTAL_QUESTIONS,
    compute_slot_target_order,
    skill_reached_levels,
    weak_skills_by_level,
    fallback_level_orders,
    next_pair_target_order,
    propose_starting_level_order,
    writing_target_order,
)
from app.modules.questions.services.question_rules import resolve_audio_verified_flag

STATES = (
    ("da_tra_loi", True),   # Trả lời đúng
    ("da_tra_loi", False),  # Trả lời sai
    ("bo_qua", False),      # Chủ động bỏ qua
    ("loi_ky_thuat", False) # Lỗi kỹ thuật âm thanh / hiển thị
)


def _outcome(action, right, target):
    return {"trang_thai_thao_tac": action, "dung": right,
            "cap_muc_tieu_thu_tu": target, "cap_thuc_te_thu_tu": target}


def test_exhaustive_4096_adaptive_combinations_at46():
    """AT46: vét cạn 4^6 tổ hợp câu 1..6, rồi suy câu 7..10; mọi cấp phải nằm trong 1..4."""
    count = 0
    for combo in itertools.product(STATES, repeat=6):
        count += 1
        prior: dict[int, dict] = {}
        for slot_pos in range(1, 7):
            target = compute_slot_target_order(slot_pos, prior)
            assert target in (1, 2, 3, 4), f"Câu {slot_pos} sinh cấp ngoài miền 1..4: {target}"
            action, is_right = combo[slot_pos - 1]
            prior[slot_pos] = _outcome(action, is_right, target)

        # Câu mở bậc thang luôn thăm dò HSK 2
        assert prior[1]["cap_muc_tieu_thu_tu"] == 2
        assert prior[4]["cap_muc_tieu_thu_tu"] == 2
        assert prior[7]["cap_muc_tieu_thu_tu"] if 7 in prior else True

        # Bậc thang 3 bước: câu sau bám cấp thực tế của câu liền trước
        for prev_pos, cur_pos in ((1, 2), (2, 3), (4, 5), (5, 6)):
            expected = next_pair_target_order(
                prior[prev_pos]["trang_thai_thao_tac"],
                prior[prev_pos]["dung"],
                prior[prev_pos]["cap_muc_tieu_thu_tu"],
                prior[prev_pos]["cap_thuc_te_thu_tu"],
            )
            assert prior[cur_pos]["cap_muc_tieu_thu_tu"] == expected

        t7 = compute_slot_target_order(7, prior)
        assert t7 == 2
        prior[7] = _outcome("da_tra_loi", True, t7)
        t8 = compute_slot_target_order(8, prior)
        assert t8 == next_pair_target_order("da_tra_loi", True, t7, t7)
        prior[8] = _outcome("da_tra_loi", True, t8)

        t9 = compute_slot_target_order(9, prior)
        assert t9 in (1, 2, 3, 4)
        prior[9] = _outcome("da_tra_loi", True, t9)
        t10 = compute_slot_target_order(10, prior)
        assert t10 == t9, "Câu sắp xếp phải cùng cấp với câu dịch ngay trước"

    assert count == 4096


def test_slot_spec_has_no_multiple_choice():
    """Chốt với chủ dự án: khảo sát đo mức độ hiểu, mọi câu đều phải tự tạo câu trả lời."""
    assert TOTAL_QUESTIONS == 10
    assert set(SLOT_SPEC) == set(range(1, 11))
    choice_types = {"chon_mot", "dung_sai", "chon_bo_chung"}
    for pos, spec in SLOT_SPEC.items():
        assert spec["dang"], f"Câu {pos} chưa khai báo dạng"
        assert not (set(spec["dang"]) & choice_types), f"Câu {pos} còn dùng dạng trắc nghiệm"
    auto_graded = {"dien_chu", "sap_xep"}
    anchor_slots = [p for p, s in SLOT_SPEC.items() if set(s["dang"]) <= auto_graded]
    assert len(anchor_slots) >= 3, "Cần ít nhất 3 câu chấm máy làm điểm neo để phát hiện AI trôi"


def test_pair_and_writing_edge_cases():
    """Lỗi kỹ thuật không phạt tụt cấp; câu Viết tính theo cấp thực tế của 6 câu đầu."""
    assert next_pair_target_order("loi_ky_thuat", None, 2) == 2
    assert next_pair_target_order("da_tra_loi", True, 2) == 3
    assert next_pair_target_order("da_tra_loi", False, 2) == 1
    assert next_pair_target_order("bo_qua", False, 2) == 1

    # Đúng 2 câu HSK 3 ở câu 2 và câu 5 -> câu Viết lên HSK 4
    outcomes_hsk4 = [
        {"trang_thai_thao_tac": "da_tra_loi", "dung": True, "cap_thuc_te_thu_tu": 2},
        {"trang_thai_thao_tac": "da_tra_loi", "dung": True, "cap_thuc_te_thu_tu": 3},
        {"trang_thai_thao_tac": "da_tra_loi", "dung": True, "cap_thuc_te_thu_tu": 2},
        {"trang_thai_thao_tac": "da_tra_loi", "dung": True, "cap_thuc_te_thu_tu": 2},
        {"trang_thai_thao_tac": "da_tra_loi", "dung": True, "cap_thuc_te_thu_tu": 3},
        {"trang_thai_thao_tac": "da_tra_loi", "dung": True, "cap_thuc_te_thu_tu": 2},
    ]
    assert writing_target_order(outcomes_hsk4) == 4

    # Một câu HSK 3 bị lỗi kỹ thuật -> chỉ còn 1 bằng chứng cao -> câu Viết ở HSK 3
    outcomes_tech_err = [dict(o) for o in outcomes_hsk4]
    outcomes_tech_err[1] = {"trang_thai_thao_tac": "loi_ky_thuat", "dung": False, "cap_thuc_te_thu_tu": 3}
    assert writing_target_order(outcomes_tech_err) == 3


def test_pair_branch_uses_actual_level_when_fallback():
    """Khi ngân hàng thiếu câu ở cấp thăm dò, nhánh rẽ bám cấp THỰC TẾ của câu vừa làm (AT47)."""
    assert next_pair_target_order("da_tra_loi", True, 2, 1) == 2
    assert next_pair_target_order("da_tra_loi", True, 2, 2) == 3
    assert next_pair_target_order("da_tra_loi", True, 2, 3) == 4
    assert next_pair_target_order("da_tra_loi", True, 2, 4) == 4
    assert next_pair_target_order("da_tra_loi", False, 2, 3) == 2
    assert next_pair_target_order("bo_qua", False, 2, 1) == 1
    assert next_pair_target_order("loi_ky_thuat", None, 3, 1) == 3

    prior = {1: {"trang_thai_thao_tac": "da_tra_loi", "dung": True,
                 "cap_muc_tieu_thu_tu": 2, "cap_thuc_te_thu_tu": 1}}
    assert compute_slot_target_order(2, prior) == 2


def test_fallback_level_orders_at47():
    """AT47: ưu tiên chính cấp mục tiêu, sau đó cấp liền dưới trước rồi cấp liền trên."""
    assert fallback_level_orders(2, 4) == [2, 1, 3, 4]
    assert fallback_level_orders(3, 4) == [3, 2, 4, 1]
    assert fallback_level_orders(1, 4) == [1, 2, 3, 4]
    assert fallback_level_orders(4, 4) == [4, 3, 2, 1]


def test_propose_starting_level_rule():
    """Luật xếp cấp cố định (10 câu): HSK 4 cần >= 2 câu HSK 4 và >= 3 câu từ HSK 3 trở lên."""
    def right(levels):
        return [{"trang_thai_thao_tac": "da_tra_loi", "dung": True, "cap_thuc_te_thu_tu": lv} for lv in levels]

    assert propose_starting_level_order(right([1] * 10)) == 1
    assert propose_starting_level_order([]) == 1
    assert propose_starting_level_order(right([2, 2, 2])) == 2
    assert propose_starting_level_order(right([2, 3, 2, 3, 2, 3, 2, 3])) == 3
    assert propose_starting_level_order(right([2, 3, 4, 2, 3, 4, 2, 3, 4, 2])) == 4
    # 2 câu HSK 4 nhưng chỉ 2 câu từ HSK 3 trở lên -> chưa đủ bằng chứng lên HSK 4
    assert propose_starting_level_order(right([4, 4, 2, 2])) == 2

    # Bỏ qua và lỗi kỹ thuật không được tính là hiểu
    skipped = [{"trang_thai_thao_tac": "bo_qua", "dung": False, "cap_thuc_te_thu_tu": 3} for _ in range(5)]
    assert propose_starting_level_order(skipped) == 1
    tech = [{"trang_thai_thao_tac": "loi_ky_thuat", "dung": False, "cap_thuc_te_thu_tu": 4} for _ in range(5)]
    assert propose_starting_level_order(tech) == 1


def test_weak_skills_by_level():
    def o(kn, lv, dung=True, st="da_tra_loi"):
        return {"ky_nang": kn, "trang_thai_thao_tac": st, "dung": dung, "cap_thuc_te_thu_tu": lv}

    # Xếp HSK 3: Nghe chỉ đúng tới HSK 2 -> yếu; Từ vựng/Đọc đạt HSK 3+ -> không yếu
    outs = [o("tu_vung", 2), o("tu_vung", 3), o("tu_vung", 4, False),
            o("doc", 2), o("doc", 3), o("nghe", 2), o("nghe", 3, False)]
    assert weak_skills_by_level(outs, 3) == ["nghe"]
    # Bỏ qua hết một kỹ năng -> đạt 0, yếu nhất đứng đầu
    outs2 = outs + [o("viet", 1, False, "bo_qua"), o("viet", 1, False, "bo_qua")]
    assert weak_skills_by_level(outs2, 3) == ["viet", "nghe"]
    # Kỹ năng chỉ có lỗi kỹ thuật: không có dữ liệu, không bị coi là yếu
    assert weak_skills_by_level([o("nghe", 2, False, "loi_ky_thuat")], 2) == []
    # Xếp HSK 1: không kỹ năng nào thấp hơn được nữa trừ khi sai hết
    assert weak_skills_by_level([o("doc", 1), o("nghe", 2, False)], 1) == ["nghe"]
    # Cấp đạt từng kỹ năng: Nghe sai cả HSK 2 lẫn HSK 1 -> 0 (bài ôn lấy HSK 1, không lấy cấp chung HSK 4)
    assert skill_reached_levels([o("nghe", 2, False), o("nghe", 1, False), o("doc", 4), o("doc", 3)]) == {"nghe": 0, "doc": 4}


def test_audio_verified_flag_auto_resets():
    assert resolve_audio_verified_flag("audio/a.mp3", "audio/a.mp3", True) is True
    assert resolve_audio_verified_flag("audio/a.mp3", "audio/b.mp3", True) is False
    assert resolve_audio_verified_flag("audio/a.mp3", None, True) is False


class AdaptivePlacementUnitTests(unittest.TestCase):
    def test_exhaustive_4096_at46(self):
        test_exhaustive_4096_adaptive_combinations_at46()

    def test_no_multiple_choice(self):
        test_slot_spec_has_no_multiple_choice()

    def test_pair_and_writing_edges(self):
        test_pair_and_writing_edge_cases()

    def test_pair_branch_actual_level(self):
        test_pair_branch_uses_actual_level_when_fallback()

    def test_fallback_orders_at47(self):
        test_fallback_level_orders_at47()

    def test_starting_level_proposal(self):
        test_propose_starting_level_rule()

    def test_weak_skills(self):
        test_weak_skills_by_level()

    def test_audio_flag_reset(self):
        test_audio_verified_flag_auto_resets()


class SlotFallbackTests(unittest.TestCase):
    """Vị trí Nghe phải hạ cấp được xuống Đọc khi ngân hàng chưa có câu kèm audio (không chặn bài)."""

    def test_audio_slots_degrade_to_reading(self):
        from app.modules.placement.services.placement_service import slot_pick_stages

        for pos, spec in SLOT_SPEC.items():
            stages = slot_pick_stages(spec)
            if spec["require_audio"]:
                self.assertEqual(stages[0], (spec["ky_nang"], True), f"câu {pos}")
                self.assertIn(("doc", False), stages, f"câu {pos}")
                self.assertEqual(stages[-1], ("viet", False), f"câu {pos}")
            else:
                self.assertEqual(stages, [(spec["ky_nang"], False)], f"câu {pos}")


if __name__ == "__main__":
    unittest.main()

def test_weak_skill_insight_never_keeps_praise_text():
    """AI khen một kỹ năng mà luật xếp là yếu: phải thay bằng câu máy viết, không giữ lời khen dưới nhãn điểm yếu."""
    from app.modules.placement.services.placement_analyzer import _ensure_weak_skill_insights

    outcomes = [
        {"ky_nang": "viet", "thu_tu": 9, "trang_thai_thao_tac": "da_tra_loi", "dung": True, "cap_thuc_te_thu_tu": 2},
        {"ky_nang": "viet", "thu_tu": 10, "trang_thai_thao_tac": "da_tra_loi", "dung": False, "cap_thuc_te_thu_tu": 2},
    ]
    levels = {1: {"ten": "HSK 1"}, 2: {"ten": "HSK 2"}, 3: {"ten": "HSK 3"}}
    praise = [{"ky_nang": "viet", "loai": "diem_manh", "noi_dung": "Bạn viết rất chuẩn xác.", "bang_chung": [9]}]
    out = _ensure_weak_skill_insights(praise, outcomes, {"thu_tu": 3, "ten": "HSK 3"}, levels)
    assert out[0]["loai"] == "diem_yeu"
    assert "chuẩn xác" not in out[0]["noi_dung"] and "HSK 2" in out[0]["noi_dung"]
    assert out[0]["bang_chung"] == [9, 10]
    # Lời AI đã nói về điểm yếu/nhận xét thì giữ nguyên, chỉ đổi nhãn
    note = [{"ky_nang": "viet", "loai": "nhan_xet", "noi_dung": "Viết còn lúng túng.", "bang_chung": [10]}]
    out = _ensure_weak_skill_insights(note, outcomes, {"thu_tu": 3, "ten": "HSK 3"}, levels)
    assert (out[0]["loai"], out[0]["noi_dung"]) == ("diem_yeu", "Viết còn lúng túng.")


def test_unsure_preliminary_grade_holds_level():
    """Câu tự luận chấm sơ bộ chưa kết luận (dung=None) thì giữ cấp, không hạ cấp như câu sai."""
    from app.modules.placement.services.adaptive_rules import next_pair_target_order

    assert next_pair_target_order("da_tra_loi", None, 2, 2) == 2
    assert next_pair_target_order("da_tra_loi", None, 3, 3) == 3
    assert next_pair_target_order("da_tra_loi", False, 2, 2) == 1  # sai chắc chắn vẫn hạ
    assert next_pair_target_order("bo_qua", None, 2, 2) == 1  # bỏ qua vẫn hạ
