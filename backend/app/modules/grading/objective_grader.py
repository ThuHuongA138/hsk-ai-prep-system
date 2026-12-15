"""Bộ chấm câu hỏi dùng chung (code cho câu khách quan + AI/dự phòng tất định cho câu Viết/Dịch)."""
import re
import unicodedata

from app.integrations.ai import XIANG_JSON_SYSTEM_PROMPT, ai_ready, json_completion

CHOICE_TYPES = ("chon_mot", "dung_sai", "chon_bo_chung")
TEXT_OBJECTIVE_TYPES = ("sap_xep", "dien_chu")
OBJECTIVE_TYPES = (*CHOICE_TYPES, *TEXT_OBJECTIVE_TYPES)
AI_GRADED_TYPES = ("viet_mo", "dich_cau")

_PUNCTUATION_AND_SPACE = re.compile(r"[\s　.,!?;:'\"“”‘’。，！？；：、（）()《》…·-]+")


def normalize_answer_text(value: str | None) -> str:
    """Chuẩn hóa câu trả lời dạng chữ (gộp Unicode NFKC, bỏ khoảng trắng và dấu câu) để so khớp đáp án."""
    if not value:
        return ""
    return _PUNCTUATION_AND_SPACE.sub("", unicodedata.normalize("NFKC", value)).lower()


def correct_option_id(q: dict, options: dict) -> int | None:
    """Tìm ID phương án đúng của câu trắc nghiệm (hỗ trợ cả câu đơn và câu con dùng chung bộ phương án)."""
    if q["dang"] == "chon_bo_chung":
        shared = options[q["cau_cha_id"]]["lua_chon"]
        match = next((o for o in shared if o["thu_tu"] == q["dap_an_thu_tu"]), None)
        return match["id"] if match else None
    match = next((o for o in options[q["id"]]["lua_chon"] if o["la_dap_an_dung"]), None)
    return match["id"] if match else None


def is_correct(q: dict, answer: dict, options: dict) -> bool | None:
    """Trả về True/False cho câu chấm tự động bằng code; trả về None cho câu tự luận (viet_mo, dich_cau)."""
    if q["dang"] in CHOICE_TYPES:
        chosen_id = answer.get("phuong_an_chon_id")
        return chosen_id is not None and chosen_id == correct_option_id(q, options)
    if q["dang"] in TEXT_OBJECTIVE_TYPES:
        given = normalize_answer_text(answer.get("van_ban"))
        return bool(given) and any(
            given == normalize_answer_text(o["noi_dung"]) for o in options[q["id"]]["chap_nhan"]
        )
    return None

# dùng chung ôn and thi thử 
def grade_open_writing(
    q: dict,
    options: dict,
    student_text: str,
    *,
    mode: str = "practice",
    threshold: float | None = None,
    use_ai: bool | None = None,
) -> tuple[float, str, str, str, str] | None:
    """Chấm câu Viết / Dịch (`viet_mo`, `dich_cau`) dùng chung cho Ôn luyện và Thi thử.

    Trả `None` khi không chấm được chắc chắn (AI tắt/lỗi và không khớp nguyên văn) để chuyển Giảng viên chấm.
    """
    max_score = float(q.get("diem_toi_da") or 10.0)
    pass_threshold = float(threshold if threshold is not None else (q.get("nguong_dat") or max_score * 0.6))
    ref_text = (q.get("dich_nghia") or "").strip()
    accepted = [o["noi_dung"] for o in options.get(q["id"], {}).get("chap_nhan", []) if o.get("noi_dung")]
    must_word = (q.get("tu_bat_buoc") or "").strip()
    img_desc = (q.get("mo_ta_hinh") or "").strip()
    rubric = (
        q.get("tieu_chi_mo_ta")
        or "Đúng ngữ pháp HSK, sử dụng đúng từ bắt buộc (nếu có) và phù hợp ngữ cảnh hình/đề."
    ).strip()

    allow_ai = ai_ready() if use_ai is None else bool(use_ai)
    if allow_ai:
        style_note = (
            "Hãy chấm công tâm theo chuẩn giám khảo HSK. Nếu thiếu từ bắt buộc hoặc viết sai hoàn toàn ngữ pháp thì trừ điểm tương ứng."
            if mode == "exam"
            else "Chấm theo phong cách Cambridge Write & Improve: đánh giá khách quan, nêu rõ chỗ cần cải thiện mà giữ tinh thần khích lệ."
        )
        prompt = (
            f"Đề bài ({q['dang']}, thang điểm 0..{max_score:g}, đạt từ {pass_threshold:g}): "
            f"{q.get('noi_dung') or '(viết câu theo tranh/từ gợi ý)'}\n"
            f"Mô tả tranh (nếu có): {img_desc}\n"
            f"Từ bắt buộc (nếu có): {must_word}\n"
            f"Đáp án/nghĩa tham chiếu: {' / '.join(accepted) or ref_text}\n"
            f"Tiêu chí chấm: {rubric}\n"
            f"Bài làm của học viên: {student_text}\n\n"
            f"{style_note}\n"
            'Chỉ trả JSON: {"diem": <so>, "nhan_xet": "...", "cau_sua": "...", "ly_do_sua": "..."}'
        )
        raw = json_completion(XIANG_JSON_SYSTEM_PROMPT, prompt)
        if isinstance(raw, dict) and isinstance(raw.get("diem"), (int, float)):
            sc = max(0.0, min(max_score, round(float(raw["diem"]), 2)))
            default_note = "Đã chấm tự động theo tiêu chí HSK." if mode == "exam" else ""
            default_fix = accepted[0] if (mode == "exam" and accepted) else ""
            return (
                sc,
                str(raw.get("nhan_xet") or default_note).strip()[:500],
                str(raw.get("cau_sua") or default_fix).strip()[:500],
                str(raw.get("ly_do_sua") or "").strip()[:500],
                "ai",
            )

    txt = student_text.strip()
    norm_in = normalize_answer_text(txt)
    refs = [r for r in ([ref_text] + accepted) if r]
    if any(norm_in == normalize_answer_text(r) for r in refs):
        best_ref = (accepted[0] if accepted else txt) if mode == "exam" else refs[0]
        return max_score, "Câu viết/dịch rõ ràng, chính xác cấu trúc và ý nghĩa.", best_ref, "", "code"
    if q["dang"] == "viet_mo" and must_word and must_word not in txt:
        fail_score = round(max_score * 0.2, 2) if mode == "exam" else min(2.0, max(0.0, pass_threshold - 1))
        return (
            fail_score,
            f"Bài viết chưa sử dụng từ bắt buộc «{must_word}».",
            refs[0] if refs else "",
            f"Hãy đặt câu có chứa từ «{must_word}» đúng vị trí ngữ pháp.",
            "code",
        )
    return None
