"""Bộ chấm câu trả lời tự luận ngắn cho Đánh giá đầu vào 10 câu (chấm 3 lớp).

- Vai trò: quyết định "học viên có hiểu đúng ý câu này không" cho các câu `dich_cau` (Đọc/Nghe/Viết)
  và cung cấp bộ so khớp biến thể dùng chung, KHÔNG quyết định cấp HSK (cấp do `adaptive_rules` tính).
- Ba lớp chấm, theo thứ tự rẻ -> đắt:
  1) Lớp 1 - so khớp biến thể đã duyệt (tất định, không gọi AI).
  2) Lớp 2 - AI chấm nhị phân 2 lần độc lập, bất đồng thì gọi lần 3 lấy đa số.
  3) Lớp 3 - lưới an toàn: AI nói "hiểu" nhưng không trúng từ khoá cốt lõi nào -> hạ xuống không hiểu,
     (chống AI chấm lỏng dần theo thời gian). Cờ `can_xem_lai` chỉ trả về cho nơi gọi, chưa lưu vào CSDL.
- Không phụ thuộc CSDL và không import tầng ORM, nhờ vậy kiểm thử được mà không cần cài sqlalchemy.
"""
import re
import unicodedata

_PUNCT = re.compile(r"[\s　.,!?;:'\"“”‘’。，！？；：、（）()《》…·-]+")


def normalize_vi(value: str | None) -> str:
    """Chuẩn hoá câu trả lời: gộp Unicode, bỏ dấu câu và khoảng trắng, chuyển chữ thường."""
    if not value:
        return ""
    return _PUNCT.sub("", unicodedata.normalize("NFKC", str(value))).lower()


def strip_diacritics(value: str) -> str:
    """Bỏ dấu tiếng Việt nhưng GIỮ khoảng trắng giữa các từ (để tách token khi so khớp)."""
    text = unicodedata.normalize("NFD", str(value or ""))
    text = "".join(ch for ch in text if unicodedata.category(ch) != "Mn")
    text = text.replace("đ", "d").replace("Đ", "D").lower()
    text = _PUNCT.sub(" ", text)
    return " ".join(text.split())


def _tokens(value: str) -> set[str]:
    return {t for t in re.split(r"\s+", strip_diacritics(value)) if t}


def matches_variants(answer: str | None, variants: list[str] | tuple[str, ...]) -> bool:
    """Lớp 1: câu trả lời có khớp (đúng nguyên văn hoặc gần đúng) một biến thể đã duyệt không.

    Gần đúng = trùng khít sau khi bỏ dấu, hoặc phủ >= 80% token của biến thể ngắn nhất
    (chấp nhận thêm/bớt từ đệm như "thì", "là", "bị").
    """
    given = normalize_vi(answer)
    if not given:
        return False
    given_flat = normalize_vi(strip_diacritics(answer))
    for variant in variants or ():
        if not variant:
            continue
        if given == normalize_vi(variant):
            return True
        if given_flat and given_flat == normalize_vi(strip_diacritics(variant)):
            return True
        need = _tokens(variant)
        if need and len(need & _tokens(answer)) / len(need) >= 0.8:
            return True
    return False


def keyword_hits(answer: str | None, keywords: list[str] | tuple[str, ...]) -> int:
    """Đếm số từ khoá cốt lõi xuất hiện trong câu trả lời (so khớp không dấu, chấp nhận gõ thiếu dấu)."""
    flat = strip_diacritics(answer)
    if not flat:
        return 0
    return sum(1 for kw in keywords or () if kw and strip_diacritics(kw) in flat)


def build_keywords(q: dict, reference: str) -> list[str]:
    """Danh sách từ khoá cốt lõi: ưu tiên ô `tu_bat_buoc` của câu hỏi, nếu trống thì lấy từ nghĩa chuẩn.

    `tu_bat_buoc` là VARCHAR(20) nên chỉ chứa vài từ khoá ngắn, phân tách bằng dấu phẩy/chấm phẩy.
    """
    raw = str(q.get("tu_bat_buoc") or "").strip()
    keywords = [k.strip() for k in re.split(r"[,;|]", raw) if len(k.strip()) >= 1]
    if keywords:
        return keywords[:5]
    return [w for w in re.split(r"\s+", str(reference or "")) if len(w) >= 3][:5]


def _ai_binary_once(q: dict, reference: str, mandatory: list[str], answer: str) -> bool | None:
    """Một lần gọi AI để lấy phán quyết nhị phân; trả None nếu AI lỗi/không trả JSON hợp lệ."""
    from app.integrations.ai import XIANG_JSON_SYSTEM_PROMPT, json_completion

    y_list = "\n".join(f"- {y}" for y in mandatory) or "- (không có)"
    prompt = (
        "Bạn chấm DUY NHẤT một việc: câu tiếng Việt của học viên có diễn đạt ĐÚNG NGHĨA của câu tiếng Trung không.\n"
        "Hãy so với NGHĨA CHUẨN, không so từng chữ.\n\n"
        f"Câu gốc: {q.get('noi_dung') or ''}\n"
        f"Nghĩa chuẩn: {reference}\n"
        f"Gợi ý từ khoá (CHỈ THAM KHẢO, được phép diễn đạt bằng từ khác):\n{y_list}\n"
        f"Câu trả lời của học viên: {answer}\n\n"
        "Nguyên tắc bắt buộc:\n"
        "1. Hiểu đúng nghĩa là ĐẠT, kể cả khi dùng từ đồng nghĩa, đổi cấu trúc, thêm/bớt từ nối, "
        "thiếu dấu, sai chính tả nhẹ. Ví dụ 'tới' và 'sang', 'không đến' và 'không đi' là như nhau.\n"
        "2. Thiếu một từ phụ (phó từ, giới từ, lượng từ, từ nối) KHÔNG tính là sai nếu nghĩa chính còn đúng.\n"
        "3. Chỉ chấm KHÔNG ĐẠT khi sai lệch nghĩa thật: đảo nghĩa/phủ định sai, sai chủ thể, "
        "sai số lượng/thời gian/địa điểm, bỏ mất một ý chính, hoặc trả lời lạc đề.\n"
        "4. Câu trả lời lan man nhưng có nêu đúng ý chính thì vẫn tính ĐẠT.\n"
        "5. Không yêu cầu học viên viết giống nghĩa chuẩn.\n\n"
        "Ví dụ 1: nghĩa chuẩn 'Vì trời mưa nên chúng tôi không đi công viên'; "
        "trả lời 'Trời mưa nên tụi tôi không tới công viên' -> hieu=true.\n"
        "Ví dụ 2: nghĩa chuẩn 'Mẹ tôi thích ăn táo'; trả lời 'Má tôi rất thích ăn trái táo' -> hieu=true.\n"
        "Ví dụ 3: nghĩa chuẩn 'Cuộc họp bị hoãn đến thứ Hai tuần sau'; "
        "trả lời 'Cuộc họp bị hủy vào thứ Hai tuần sau' -> hieu=false (hoãn khác hủy).\n"
        "Ví dụ 4: nghĩa chuẩn 'Tôi không đi Bắc Kinh'; trả lời 'Tôi đi Bắc Kinh' -> hieu=false (sai phủ định).\n\n"
        'Chỉ trả JSON: {"hieu": true|false, "ly_do": "một câu ngắn"}'
    )
    data = json_completion(XIANG_JSON_SYSTEM_PROMPT, prompt)
    if not isinstance(data, dict) or not isinstance(data.get("hieu"), bool):
        return None
    return bool(data["hieu"])


def grade_meaning(q: dict, variants: list[str], answer: str | None, allow_ai: bool = True) -> dict:
    """Chấm một câu `dich_cau` theo 3 lớp. Trả dict: hieu, nguon, so_lan, ly_do, can_xem_lai, diem, diem_toi_da.

    `allow_ai=False` chỉ chạy lớp 1 (biến thể) và lớp 3 (từ khoá) — dùng cho nhánh rẽ cần kết quả
    tức thời mà không được chặn học viên chờ AI.

    Không bao giờ raise vì lỗi AI: AI hỏng thì rơi xuống lớp 3 (từ khoá) để bài khảo sát vẫn chạy được.
    """
    reference = str(q.get("dich_nghia") or "").strip()
    max_score = float(q.get("diem_toi_da") or 10.0)
    dieu_kien = float(q.get("nguong_dat") or 6.0)
    answer = (answer or "").strip()

    if not answer:
        return {"hieu": False, "nguon": "code", "so_lan": 0, "ly_do": "Bỏ trống hoặc bỏ qua.",
                "can_xem_lai": False, "diem": 0.0, "diem_toi_da": max_score, "so_tu_khoa_trung": 0}

    if matches_variants(answer, variants):
        return {"hieu": True, "nguon": "bien_the", "so_lan": 0, "ly_do": "Khớp biến thể nghĩa đã duyệt.",
                "can_xem_lai": False, "diem": max_score, "diem_toi_da": max_score, "so_tu_khoa_trung": None}

    mandatory = build_keywords(q, reference)
    # Từ khoá do người soạn đề đặt (`tu_bat_buoc`) mới đáng tin để đưa cho AI làm gợi ý và để làm
    # lưới an toàn. Nếu câu chưa có, danh sách suy từ nghĩa chuẩn chỉ là từ ngữ rời, đưa cho AI dễ
    # khiến nó đòi đủ từng chữ và chấm oan câu diễn đạt lại đúng nghĩa.
    curated = bool(str(q.get("tu_bat_buoc") or "").strip())
    ai_hints = mandatory if curated else []
    votes: list[bool] = []
    if allow_ai:
        try:
            from app.integrations.ai import ai_ready

            if ai_ready():
                for _ in range(2):
                    vote = _ai_binary_once(q, reference, ai_hints, answer)
                    if vote is not None:
                        votes.append(vote)
                if len(votes) == 2 and votes[0] != votes[1]:
                    vote = _ai_binary_once(q, reference, ai_hints, answer)
                    if vote is not None:
                        votes.append(vote)
        except Exception:
            votes = []

    can_xem_lai = False
    if votes:
        hieu = sum(1 for v in votes if v) * 2 > len(votes)
        nguon = "ai"
        ly_do = f"AI chấm {sum(1 for v in votes if v)}/{len(votes)} lần là hiểu."
        hits = keyword_hits(answer, mandatory)
        if hieu and curated and hits == 0:
            hieu = False
            can_xem_lai = True
            ly_do += " Nhưng không trúng từ khoá cốt lõi nào nên hạ xuống chưa hiểu."
        elif hieu and not curated:
            # Chưa có từ khoá do người soạn đặt: không đủ căn cứ để hạ điểm, chỉ gắn cờ rà lại.
            can_xem_lai = True
    else:
        hits = keyword_hits(answer, mandatory)
        need = max(1, (len(mandatory) + 1) // 2)
        hieu = bool(mandatory) and hits >= need
        nguon = "code"
        ly_do = f"AI không khả dụng; dùng lưới từ khoá ({hits}/{len(mandatory)})."

    return {"hieu": hieu, "nguon": nguon, "so_lan": len(votes), "ly_do": ly_do,
            "can_xem_lai": can_xem_lai, "diem": max_score if hieu else 0.0, "diem_toi_da": max_score,
            "nguong_dat": dieu_kien, "so_tu_khoa_trung": hits}
