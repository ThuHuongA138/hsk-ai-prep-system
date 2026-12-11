"""Lượt làm bài Ôn luyện (mục 4.1, 4.3, 4.4, 4.6).

- Vai trò: Xử lý mở bài học/kiểm tra cuối chủ đề, kiểm tra từng câu, trừ năng lượng, ghi Sổ tay và cộng KN.
- Luồng dữ liệu: `student_practice.py` -> `lesson_service.py` -> `grading` (chấm đúng/sai) -> ghi `luot_lam`, `cau_tra_loi`, `ket_qua_cham`, `so_tay`, `nhat_ky_thuong`.
- Xử lý ngoại lệ: Chặn ô khóa, chặn hết năng lượng ở lượt tiêu hao, chặn gửi câu sai thứ tự, chống cộng lặp KN / trừ lặp khi bấm đúp.
"""
import random

from sqlalchemy import text
from sqlalchemy.orm import Session

from app.integrations.ai import XIANG_JSON_SYSTEM_PROMPT, ai_ready, json_completion
from app.modules.common.service_errors import ConflictError, NotFoundError, RuleError
from app.modules.grading import (
    CHOICE_TYPES,
    correct_option_id,
    is_correct as _is_correct,
    load_set_items as load_items,
    normalize_answer_text,
    shuffle_choice_options as _shuffled,
    student_stem,
)
from app.modules.practice.services import path_view

CONSUMING = ("hoc_moi", "lam_lai")
KN = {"bai": ("kn_bai", 10), "cuoi_chu_de": ("kn_cuoi_chu_de", 20)}

def _lesson_scope(db: Session, ma_goc_id: int) -> dict:
    row = db.execute(
        text("""SELECT b.id, b.ma_goc_id, b.loai, b.vi_tri, b.ten, b.chu_de_id,
                       t.ten AS ten_chu_de, t.cap_do_id, t.ky_nang, c.ten AS ten_cap_do, c.thu_tu AS cap_thu_tu
                FROM noi_dung_luyen_thi b
                JOIN noi_dung_luyen_thi t ON t.ma_goc_id = b.chu_de_id AND t.trang_thai = 'da_dang'
                JOIN cap_do c ON c.id = t.cap_do_id
                WHERE b.ma_goc_id = :g AND b.loai IN ('bai', 'cuoi_chu_de') AND b.trang_thai = 'da_dang'"""),
        {"g": ma_goc_id},
    ).mappings().first()
    if row is None:
        raise NotFoundError()
    return dict(row)


def _slot_state(db: Session, uid: int, lesson: dict) -> dict:
    level = next((l for l in path_view.levels(db) if l["id"] == lesson["cap_do_id"]), None)
    if level is None or not path_view.level_open(level, lesson["ky_nang"], path_view.opened_levels(db, uid, lesson["ky_nang"])):
        raise ConflictError("Cấp này của kỹ năng chưa mở")
    for land in path_view.build_map(db, uid, lesson["cap_do_id"], lesson["ky_nang"]):
        for slot in land["o"]:
            if slot.get("ma_goc_id") == lesson["ma_goc_id"]:
                return slot
    raise NotFoundError()


def out_of_energy_message(db: Session, uid: int, max_energy: int) -> str:
    """Gợi ý cách hồi năng lượng đúng với tình trạng thật của học viên, không chỉ vào chỗ không còn tác dụng."""
    from app.modules.mistake_notebook.services.notebook_service import (
        RECOVERY_DAILY_LIMIT, recoveries_today, reviewable_count,
    )

    left = max(0, RECOVERY_DAILY_LIMIT - recoveries_today(db, uid))
    head = f"Hết năng lượng (0/{max_energy})."
    if left and reviewable_count(db, uid):
        return (f"{head} Vào Sổ tay câu sai, ôn củng cố điểm yếu và tự làm đúng từ 80% để hồi +1 năng lượng "
                f"(hôm nay còn {left}/{RECOVERY_DAILY_LIMIT} lượt), hoặc nhận thưởng Nhiệm vụ ngày.")
    reason = "Hôm nay bạn đã dùng hết lượt hồi năng lượng từ Sổ tay câu sai." if not left else "Chưa có câu củng cố điểm yếu có thể ôn ngay."
    return (f"{head} {reason} Hãy nhận thưởng Nhiệm vụ ngày nếu còn; năng lượng sẽ hồi đầy vào ngày mai. "
            "Trong lúc chờ, bạn vẫn ôn lại các bài đã học (không tốn năng lượng).")


def start_lesson(db: Session, ma_goc_id: int, uid: int) -> int:
    try:
        db.execute(text("SELECT id FROM nguoi_dung WHERE id = :u FOR UPDATE"), {"u": uid})
        energy, max_energy = path_view.sync_user_energy(db, uid, auto_commit=False)
        lesson = _lesson_scope(db, ma_goc_id)
        slot = _slot_state(db, uid, lesson)
        if slot.get("luot_dang_lam"):
            db.commit()
            return int(slot["luot_dang_lam"])
        if slot["trang_thai"] == "khoa":
            raise ConflictError("Ô này chưa mở. Hãy hoàn thành ô trước.")
        purpose = {"da_xong": "on_lai", "da_vuot": "on_lai", "chua_dat": "lam_lai"}.get(slot["trang_thai"], "hoc_moi")
        # HSK 1 (cap_thu_tu <= 1): miễn năng lượng để người mới thoải mái ôn luyện, không bị kẹt.
        if purpose in CONSUMING and int(lesson.get("cap_thu_tu") or 1) >= 2 and energy <= 0:
            raise ConflictError(out_of_energy_message(db, uid, max_energy))
        items, questions, _ = load_items(db, lesson["id"], resolve=True)
        if not items:
            raise RuleError("Bài chưa có câu hỏi")
        result = db.execute(
            text("""INSERT INTO luot_lam (nguoi_dung_id, bo_de_id, muc_dich, trang_thai, vi_tri_hien_tai)
                    VALUES (:u, :b, :m, 'dang_lam', 1)"""),
            {"u": uid, "b": lesson["id"], "m": purpose},
        )
        luot_id = int(result.lastrowid)
        order = [i["cau_hoi_id"] for i in items]
        random.SystemRandom().shuffle(order)
        for pos, qid in enumerate(order, start=1):
            db.execute(
                text("INSERT INTO cau_tra_loi (luot_lam_id, cau_hoi_id, thu_tu, seed_xao) VALUES (:l, :q, :t, :s)"),
                {"l": luot_id, "q": qid, "t": pos, "s": random.SystemRandom().randrange(1, 2**31)},
            )
        db.commit()
        return luot_id
    except Exception:
        db.rollback()
        raise


def _lock(db: Session, luot_id: int, uid: int) -> dict:
    row = db.execute(
        text("""SELECT l.id, l.nguoi_dung_id, l.bo_de_id, l.muc_dich, l.trang_thai, l.vi_tri_hien_tai, l.bat_dau_luc,
                       b.ma_goc_id, b.loai, c.thu_tu AS cap_thu_tu
                FROM luot_lam l JOIN noi_dung_luyen_thi b ON b.id = l.bo_de_id
                LEFT JOIN noi_dung_luyen_thi t ON t.id = (
                    SELECT x.id FROM noi_dung_luyen_thi x WHERE x.ma_goc_id = b.chu_de_id AND x.loai = 'chu_de'
                    ORDER BY (x.trang_thai = 'da_dang') DESC, x.phien_ban DESC LIMIT 1
                )
                LEFT JOIN cap_do c ON c.id = t.cap_do_id
                WHERE l.id = :id AND b.loai IN ('bai', 'cuoi_chu_de') FOR UPDATE"""),
        {"id": luot_id},
    ).mappings().first()
    if row is None or row["nguoi_dung_id"] != uid:
        raise NotFoundError()
    return dict(row)


def _answers(db: Session, luot_id: int) -> list[dict]:
    rows = db.execute(
        text("""SELECT a.id, a.cau_hoi_id, a.thu_tu, a.seed_xao, a.trang_thai_thao_tac,
                       a.phuong_an_chon_id, a.van_ban, a.xac_nhan_luc, a.xem_loi_giai_luc,
                       a.phien_ban_luu, a.nang_luong_tru, v.diem, v.nhan_xet, v.cau_sua, v.ly_do_sua
                FROM cau_tra_loi a LEFT JOIN v_ket_qua_hien_hanh v ON v.cau_tra_loi_id = a.id
                WHERE a.luot_lam_id = :l ORDER BY a.thu_tu"""),
        {"l": luot_id},
    ).mappings().all()
    return [dict(r) for r in rows]


def _pass_mark(q: dict) -> float:
    return float(q["nguong_dat"] or 6.0) if q["dang"] in ("viet_mo", "dich_cau") else 1.0


def _grade_open_writing(q: dict, options: dict, student_text: str) -> tuple[float, str, str, str, str] | None:
    """Chấm câu Viết / Dịch trong Ôn luyện theo mô hình hướng dẫn của Cambridge Write & Improve.

    Trả None khi không chấm được một cách tin cậy (AI tắt hoặc lỗi, bài không khớp nguyên văn đáp án):
    câu được ghi `ket_qua_cham.trang_thai = 'loi'` để Giảng viên chấm, không tính là học viên làm sai."""
    max_score = float(q.get("diem_toi_da") or 10.0)
    threshold = _pass_mark(q)
    ref_ans = (q.get("dich_nghia") or "").strip()
    accepted = [o["noi_dung"] for o in options[q["id"]]["chap_nhan"] if o.get("noi_dung")]
    must_word = (q.get("tu_bat_buoc") or "").strip()
    rubric = (q.get("tieu_chi_mo_ta") or "Đúng ý nghĩa, ngữ pháp HSK và dùng từ tự nhiên.").strip()

    if ai_ready():
        prompt = (
            f"Đề bài ({q['dang']}): {q.get('noi_dung') or ''}\n"
            f"Mô tả tranh (nếu có): {q.get('mo_ta_hinh') or ''}\n"
            f"Từ bắt buộc (nếu có): {must_word}\n"
            f"Đáp án/nghĩa tham chiếu: {ref_ans or ' / '.join(accepted)}\n"
            f"Tiêu chí (0..{max_score:g}, đạt từ {threshold:g}): {rubric}\n"
            f"Bài làm của học viên: {student_text}\n\n"
            "Chấm theo phong cách Cambridge Write & Improve: đánh giá khách quan, nêu rõ chỗ cần cải thiện mà giữ tinh thần khích lệ.\n"
            'Chỉ trả JSON: {"diem": <so>, "nhan_xet": "...", "cau_sua": "...", "ly_do_sua": "..."}'
        )
        raw = json_completion(XIANG_JSON_SYSTEM_PROMPT, prompt)
        if isinstance(raw, dict) and isinstance(raw.get("diem"), (int, float)):
            sc = max(0.0, min(max_score, round(float(raw["diem"]), 2)))
            return (
                sc,
                str(raw.get("nhan_xet") or "").strip()[:500],
                str(raw.get("cau_sua") or "").strip()[:500],
                str(raw.get("ly_do_sua") or "").strip()[:500],
                "ai",
            )

    # Dự phòng tất định: chỉ kết luận khi chắc chắn, còn lại để Giảng viên chấm (không đoán điểm bằng so từ)
    norm_in = normalize_answer_text(student_text)
    refs = [r for r in ([ref_ans] + accepted) if r]
    if any(norm_in == normalize_answer_text(r) for r in refs):
        return max_score, "Câu viết/dịch rõ ràng, chính xác cấu trúc và ý nghĩa.", refs[0], "", "code"
    if q["dang"] == "viet_mo" and must_word and must_word not in student_text:
        return (min(2.0, max(0.0, threshold - 1)), f"Bài viết chưa sử dụng từ bắt buộc «{must_word}».", refs[0] if refs else "",
                f"Hãy đặt câu có chứa từ «{must_word}» đúng vị trí ngữ pháp.", "code")
    return None


PENDING_NOTE = "Chưa chấm tự động được câu này. Giảng viên sẽ chấm và kết quả hiện ở bài làm; câu không bị tính sai, không trừ năng lượng."


def _feedback(q: dict, options: dict, answer: dict, energy_cut: int, word: dict | None = None) -> dict:
    is_skipped = answer.get("trang_thai_thao_tac") == "bo_qua" or (answer["phuong_an_chon_id"] is None and not answer["van_ban"])
    dung = (not is_skipped) and answer["diem"] is not None and float(answer["diem"]) >= _pass_mark(q)
    # Chuẩn Cambridge: khi học viên bấm Bỏ qua, tuyệt đối KHÔNG tự động lộ đáp án hay lời giải
    if is_skipped:
        return {
            "dung": False,
            "bo_qua": True,
            "dap_an_id": None,
            "dap_an_chap_nhan": [],
            "giai_thich": None,
            "dich_nghia": None,
            "loi_nghe": None,
            "diem": 0,
            "diem_toi_da": float(q.get("diem_toi_da") or 1.0),
            "nhan_xet": None,
            "cau_sua": None,
            "ly_do_sua": None,
            "nang_luong_tru": energy_cut,
            "tu_vung": None,
        }

    pending = q["dang"] in ("viet_mo", "dich_cau") and answer.get("diem") is None
    if pending:  # chờ Giảng viên chấm: chưa kết luận đúng/sai nên chưa hiện đáp án
        return {
            "dung": False, "bo_qua": False, "cho_cham": True,
            "dap_an_id": None, "dap_an_chap_nhan": [], "giai_thich": None, "dich_nghia": None, "loi_nghe": None,
            "diem": None, "diem_toi_da": float(q.get("diem_toi_da") or 1.0),
            "nhan_xet": PENDING_NOTE, "cau_sua": None, "ly_do_sua": None,
            "nang_luong_tru": energy_cut, "tu_vung": None,
        }
    return {
        "dung": dung,
        "bo_qua": False,
        "cho_cham": False,
        "dap_an_id": correct_option_id(q, options) if q["dang"] in CHOICE_TYPES else None,
        "dap_an_chap_nhan": [o["noi_dung"] for o in options[q["id"]]["chap_nhan"]],
        "giai_thich": q["giai_thich"],
        "dich_nghia": q["dich_nghia"],
        "loi_nghe": q["loi_nghe"],
        "diem": float(answer["diem"]) if answer.get("diem") is not None else 0.0,
        "diem_toi_da": float(q.get("diem_toi_da") or 1.0),
        "nhan_xet": answer.get("nhan_xet"),
        "cau_sua": answer.get("cau_sua"),
        "ly_do_sua": answer.get("ly_do_sua"),
        "nang_luong_tru": energy_cut,
        "tu_vung": word,
    }


def _word(db: Session, tu_vung_id: int | None) -> dict | None:
    if not tu_vung_id:
        return None
    row = db.execute(
        text("""SELECT id, chu_han, pinyin, nghia, vd_cau, vd_pinyin, vd_nghia, vd_audio FROM tu_vung
                WHERE id = :id"""),
        {"id": tu_vung_id},
    ).mappings().first()
    return dict(row) if row else None


def _word_for_question(db: Session, q: dict, options: dict) -> dict | None:
    """Tìm từ mục đầy đủ (chữ Hán, pinyin, nghĩa, câu ví dụ) cho câu hỏi sau khi học viên đã kiểm tra đáp án."""
    direct = _word(db, q.get("tu_vung_id"))
    if direct:
        return direct
    if q.get("ky_nang") != "tu_vung":
        return None
    candidates: list[str] = []
    stem = (q.get("noi_dung") or "").strip()
    if stem and len(stem) <= 8 and "（" not in stem and "(" not in stem and "_" not in stem:
        candidates.append(stem)
    if q["dang"] in CHOICE_TYPES:
        right_id = correct_option_id(q, options)
        owner = q["cau_cha_id"] if q["dang"] == "chon_bo_chung" else q["id"]
        right_opt = next((o for o in options[owner]["lua_chon"] if o["id"] == right_id), None)
        if right_opt and right_opt.get("noi_dung"):
            han = right_opt["noi_dung"].split("[", 1)[0].strip()
            if han and len(han) <= 8:
                candidates.append(han)
    for cand in candidates:
        row = db.execute(
            text("""SELECT id, chu_han, pinyin, nghia, vd_cau, vd_pinyin, vd_nghia, vd_audio FROM tu_vung
                    WHERE chu_han = :h AND trang_thai = 'xuat_ban'
                    ORDER BY (cap_do_id = :c) DESC, id ASC LIMIT 1"""),
            {"h": cand, "c": q.get("cap_do_id") or 0},
        ).mappings().first()
        if row:
            return dict(row)
    return None


def _summary(db: Session, attempt: dict, lesson_row: dict, answers: list[dict], questions: dict) -> dict:
    total = len(answers)
    right = sum(1 for a in answers if a["diem"] is not None and float(a["diem"]) >= _pass_mark(questions[a["cau_hoi_id"]]))
    passed = total > 0 and right == total
    kn = 0
    nl_thuong = 0
    reason, _ = KN[lesson_row["loai"]]
    if passed:
        got = db.execute(
            text("""SELECT so_luong FROM nhat_ky_nang_luong_kinh_nghiem
                    WHERE nguoi_dung_id = :u AND luot_lam_id = :l AND ly_do = :r LIMIT 1"""),
            {"u": attempt["nguoi_dung_id"], "l": attempt["id"], "r": reason},
        ).scalar_one_or_none()
        kn = int(got or 0)
        if lesson_row["loai"] == "cuoi_chu_de":
            got_nl = db.execute(
                text("""SELECT so_luong FROM nhat_ky_nang_luong_kinh_nghiem
                        WHERE nguoi_dung_id = :u AND luot_lam_id = :l AND ly_do = 'thuong_cuoi_chu_de' LIMIT 1"""),
                {"u": attempt["nguoi_dung_id"], "l": attempt["id"]},
            ).scalar_one_or_none()
            nl_thuong = int(got_nl or 0)
    wrong = [
        {"thu_tu": a["thu_tu"], "noi_dung": questions[a["cau_hoi_id"]]["noi_dung"]}
        for a in answers
        if not (a["diem"] is not None and float(a["diem"]) >= _pass_mark(questions[a["cau_hoi_id"]]))
        and a.get("trang_thai_thao_tac") != "bo_qua"
        and not (a["diem"] is None and questions[a["cau_hoi_id"]]["dang"] in ("viet_mo", "dich_cau"))  # đang chờ chấm
    ]
    skipped = [{"thu_tu": a["thu_tu"], "noi_dung": questions[a["cau_hoi_id"]]["noi_dung"]}
               for a in answers if a.get("trang_thai_thao_tac") == "bo_qua"]
    pending = sum(1 for a in answers if a["diem"] is None and a.get("trang_thai_thao_tac") == "da_tra_loi"
                  and questions[a["cau_hoi_id"]]["dang"] in ("viet_mo", "dich_cau"))
    return {
        "so_dung": right,
        "tong": total,
        "dat": passed,
        "kn_nhan": kn,
        "nang_luong_thuong": nl_thuong,
        "ly_do_kn": reason if kn else None,
        "cau_can_on": wrong,
        "cau_bo_qua": skipped,
        "so_cau_cho_cham": pending,
    }


def get_attempt(db: Session, luot_id: int, uid: int) -> dict:
    attempt = _lock(db, luot_id, uid)
    db.commit()
    lesson_row = db.execute(
        text("""SELECT b.id, b.ma_goc_id, b.loai, b.vi_tri, b.ten, b.chu_de_id
                FROM noi_dung_luyen_thi b
                WHERE b.id = :id"""),
        {"id": attempt["bo_de_id"]},
    ).mappings().one()
    land = db.execute(
        text("""SELECT t.ten, t.cap_do_id, t.ky_nang, c.ten AS ten_cap_do, c.thu_tu AS cap_thu_tu
                FROM noi_dung_luyen_thi t JOIN cap_do c ON c.id = t.cap_do_id
                WHERE t.ma_goc_id = :g ORDER BY (t.trang_thai = 'da_dang') DESC, t.phien_ban DESC LIMIT 1"""),
        {"g": lesson_row["chu_de_id"]},
    ).mappings().one()
    _, questions, options = load_items(db, attempt["bo_de_id"], luot_id, resolve=True)
    answers = _answers(db, luot_id)
    items = []
    for a in answers:
        q = questions[a["cau_hoi_id"]]
        parent = questions[q["cau_cha_id"]] if q["cau_cha_id"] else None
        confirmed = a["xac_nhan_luc"] is not None
        is_retry_challenge = (
            attempt["muc_dich"] == "lam_lai"
            and not confirmed
            and q["dang"] == "chon_mot"
            and not q["tep_hinh"]
            and not q["tep_audio"]
        )
        word_info = (
            _word_for_question(db, q, options)
            if (confirmed or (is_retry_challenge and land["ky_nang"] == "tu_vung"))
            else None
        )
        stem_pinyin = None if is_retry_challenge else q["pinyin"]
        retry_context = (
            word_info["vd_cau"]
            if is_retry_challenge and word_info and word_info.get("vd_cau") and (q["noi_dung"] or "").strip() == word_info["chu_han"]
            else None
        )
        opts_out = _shuffled(q, options, a["seed_xao"])
        if is_retry_challenge:
            opts_out = [
                {
                    **o,
                    "noi_dung": o["noi_dung"].split("[", 1)[0].strip() if "[" in (o.get("noi_dung") or "") else o["noi_dung"],
                }
                for o in opts_out
            ]
        items.append({
            "thu_tu": a["thu_tu"],
            "cau_hoi": {
                "id": q["id"],
                "dang": q["dang"],
                "noi_dung": student_stem(q),
                "pinyin": stem_pinyin,
                "thu_thach_lam_lai": is_retry_challenge,
                "ngu_canh_lam_lai": retry_context,
                "tep_hinh": q["tep_hinh"],
                "tep_audio": q["tep_audio"],
                "mo_ta_hinh": q["mo_ta_hinh"],
                "nghia_cau": q["dich_nghia"] if q["dang"] == "sap_xep" else None,
                "tu_bat_buoc": q["tu_bat_buoc"],
            },
            "ngu_lieu": parent and {
                "noi_dung": parent["noi_dung"],
                "pinyin": None if is_retry_challenge else parent["pinyin"],
                "tep_hinh": parent["tep_hinh"],
                "tep_audio": parent["tep_audio"],
            },
            "phuong_an": opts_out,
            "tra_loi": {"phuong_an_chon_id": a["phuong_an_chon_id"], "van_ban": a["van_ban"]} if confirmed else None,
            "ket_qua": _feedback(q, options, a, int(a["nang_luong_tru"]), word_info) if confirmed else None,
        })
    cap_thu_tu = int(land.get("cap_thu_tu") or 1)
    free_energy = cap_thu_tu <= 1
    return {
        "id": luot_id,
        "trang_thai": attempt["trang_thai"],
        "muc_dich": attempt["muc_dich"],
        "tieu_hao": attempt["muc_dich"] in CONSUMING and not free_energy,
        "bai": {
            "ma_goc_id": lesson_row["ma_goc_id"],
            "ten": lesson_row["ten"],
            "loai": lesson_row["loai"],
            "vi_tri": lesson_row["vi_tri"],
            "chu_de": land["ten"],
            "ky_nang": land["ky_nang"],
            "cap_do_id": land["cap_do_id"],
            "ten_cap_do": land["ten_cap_do"],
            "cap_thu_tu": cap_thu_tu,
            "mien_nang_luong": free_energy,
        },
        "cau_hoi": items,
        "ket_qua": _summary(db, attempt, lesson_row, answers, questions) if attempt["trang_thai"] == "da_nop" else None,
        **path_view.energy_and_kn(db, uid),
    }


def check_answer(db: Session, luot_id: int, uid: int, body) -> dict:
    try:
        attempt = _lock(db, luot_id, uid)
        if attempt["trang_thai"] != "dang_lam":
            raise ConflictError("Lượt này đã kết thúc")
        answers = _answers(db, luot_id)
        answer = next((a for a in answers if a["cau_hoi_id"] == body.cau_hoi_id), None)
        if answer is None:
            raise RuleError("Câu hỏi không thuộc lượt này")
        _, questions, options = load_items(db, attempt["bo_de_id"], luot_id, resolve=True)
        q = questions[answer["cau_hoi_id"]]
        if answer["xac_nhan_luc"] is not None:  # Gửi lặp: trả lại kết quả cũ, không trừ thêm
            w_dup = _word_for_question(db, q, options)
            db.commit()
            return {"ket_qua": _feedback(q, options, answer, int(answer["nang_luong_tru"]), w_dup), "ket_thuc": False,
                    **path_view.energy_and_kn(db, uid)}
        first_open = next(a for a in answers if a["xac_nhan_luc"] is None)
        if first_open["id"] != answer["id"]:
            raise ConflictError("Hãy trả lời các câu theo thứ tự")

        option_id, van_ban = None, None
        if q["dang"] in CHOICE_TYPES:
            if body.phuong_an_chon_id is not None:
                if body.phuong_an_chon_id not in {o["id"] for o in _shuffled(q, options, None)}:
                    raise RuleError("Phương án không thuộc câu hỏi")
                option_id = body.phuong_an_chon_id
        else:
            van_ban = (body.van_ban or "").strip() or None
        is_skipped = option_id is None and van_ban is None
        trang_thai_tt = "bo_qua" if is_skipped else "da_tra_loi"

        # Nếu là câu Dịch / Viết mở và có nhập bài làm -> đóng giao dịch đọc trước khi gọi AI chấm kiểu Write & Improve
        diem_cham, nx_cham, cs_cham, ld_cham, nguon_cham = 0.0, None, None, None, "code"
        pending = False  # AI không chấm được: chờ Giảng viên, không tính sai
        if not is_skipped and q["dang"] in ("viet_mo", "dich_cau"):
            db.rollback()
            graded = _grade_open_writing(q, options, van_ban)
            if graded is None:
                pending, diem_cham = True, None
                nguon_cham = "ai" if ai_ready() else "code"
            else:
                diem_cham, nx_cham, cs_cham, ld_cham, nguon_cham = graded
            attempt = _lock(db, luot_id, uid)
            if attempt["trang_thai"] != "dang_lam":
                raise ConflictError("Lượt này đã kết thúc")
            answers = _answers(db, luot_id)
            answer = next((a for a in answers if a["cau_hoi_id"] == body.cau_hoi_id), None)
            if answer["xac_nhan_luc"] is not None:
                w_dup = _word_for_question(db, q, options)
                db.commit()
                return {"ket_qua": _feedback(q, options, answer, int(answer["nang_luong_tru"]), w_dup), "ket_thuc": False,
                        **path_view.energy_and_kn(db, uid)}
            correct = (not pending) and diem_cham >= _pass_mark(q)
        else:
            answer.update({"phuong_an_chon_id": option_id, "van_ban": van_ban, "trang_thai_thao_tac": trang_thai_tt})
            correct = (not is_skipped) and bool(_is_correct(q, answer, options))
            diem_cham = 1.0 if correct else 0.0

        cut = 0
        if not correct and not pending:
            # HSK 1 miễn năng lượng; từ HSK 2 trở lên giữ nguyên quy tắc trừ 1 năng lượng khi trả lời sai/bỏ qua.
            if attempt["muc_dich"] in CONSUMING and int(attempt.get("cap_thu_tu") or 1) >= 2:
                db.execute(text("SELECT id FROM nguoi_dung WHERE id = :u FOR UPDATE"), {"u": uid})
                energy, _ = path_view.sync_user_energy(db, uid, auto_commit=False)
                cut = 1 if energy > 0 else 0
                if cut:
                    db.execute(text("UPDATE nguoi_dung SET nang_luong = nang_luong - 1 WHERE id = :u"), {"u": uid})
            # Chỉ câu trả lời sai mới vào Sổ tay; câu Bỏ qua không tính là sai kiến thức.
            # Câu Viết/Dịch không vào: lượt ôn Sổ tay chỉ chấm tự động được, câu sẽ kẹt "Cần ôn" mãi.
            if not is_skipped and q["dang"] not in ("viet_mo", "dich_cau"):
                db.execute(
                    text("""INSERT INTO so_tay_cau_sai (nguoi_dung_id, cau_hoi_goc_id, trang_thai, han_on, cap_nhat_luc)
                            VALUES (:u, :g, 'can_on', CURDATE(), NOW())
                            ON DUPLICATE KEY UPDATE trang_thai = 'can_on', han_on = CURDATE(), cap_nhat_luc = NOW()"""),
                    {"u": uid, "g": q["ma_goc_id"]},
                )
        new_pbl = int(answer.get("phien_ban_luu") or 0) + 1
        # Chuẩn AT45 & Cambridge Write & Improve: không tự ghi xem_loi_giai_luc khi kiểm tra câu;
        # chỉ ghi xem_loi_giai_luc = NOW() khi học viên chủ động bấm mở xem đáp án/lời giải đối chiếu.
        db.execute(
            text("""UPDATE cau_tra_loi
                    SET phuong_an_chon_id = :o, van_ban = :v, trang_thai_thao_tac = :tt,
                        xac_nhan_luc = NOW(),
                        phien_ban_luu = :pbl, nang_luong_tru = :c
                    WHERE id = :id"""),
            {
                "o": option_id, "v": van_ban, "tt": trang_thai_tt,
                "pbl": new_pbl, "c": cut, "id": answer["id"],
            },
        )
        db.execute(
            text("""INSERT INTO ket_qua_cham_cau_tra_loi (cau_tra_loi_id, lan, nguon, trang_thai, phien_ban_luu, diem, nhan_xet, cau_sua, ly_do_sua)
                    VALUES (:a, 1, :ng, :st, :pbl, :d, :nx, :cs, :ld)"""),
            {
                "a": answer["id"], "ng": nguon_cham, "st": "loi" if pending else "hoan_tat", "pbl": new_pbl,
                "d": diem_cham, "nx": nx_cham, "cs": cs_cham, "ld": ld_cham,
            },
        )
        answer.update({
            "phuong_an_chon_id": option_id,
            "van_ban": van_ban,
            "trang_thai_thao_tac": trang_thai_tt,
            "diem": diem_cham,
            "nhan_xet": nx_cham,
            "cau_sua": cs_cham,
            "ly_do_sua": ld_cham,
            "xac_nhan_luc": True,
        })
        db.execute(text("UPDATE luot_lam SET vi_tri_hien_tai = :v WHERE id = :id"), {"v": answer["thu_tu"] + 1, "id": luot_id})

        finished = all(a["xac_nhan_luc"] is not None for a in answers)
        if finished:
            db.execute(text("UPDATE luot_lam SET trang_thai = 'da_nop', nop_luc = NOW(), ly_do_nop = 'nop_tay' WHERE id = :id"), {"id": luot_id})
            passed = all(a["diem"] is not None and float(a["diem"]) >= _pass_mark(questions[a["cau_hoi_id"]]) for a in answers)
            if passed:
                reason, amount = KN[attempt["loai"]]
                db.execute(
                    text("""INSERT IGNORE INTO nhat_ky_nang_luong_kinh_nghiem (nguoi_dung_id, luot_lam_id, ly_do, so_luong, bo_de_goc_id)
                            VALUES (:u, :l, :r, :n, :g)"""),
                    {"u": uid, "l": luot_id, "r": reason, "n": amount, "g": attempt["ma_goc_id"]},
                )
                if attempt["loai"] == "cuoi_chu_de" and attempt["muc_dich"] in CONSUMING:
                    db.execute(text("SELECT id FROM nguoi_dung WHERE id = :u FOR UPDATE"), {"u": uid})
                    cur_e, max_e = path_view.sync_user_energy(db, uid, auto_commit=False)
                    if cur_e < max_e:
                        ins_e = db.execute(
                            text("""INSERT IGNORE INTO nhat_ky_nang_luong_kinh_nghiem (nguoi_dung_id, luot_lam_id, ly_do, so_luong)
                                    VALUES (:u, :l, 'thuong_cuoi_chu_de', 1)"""),
                            {"u": uid, "l": luot_id},
                        )
                        if ins_e.rowcount:
                            db.execute(text("UPDATE nguoi_dung SET nang_luong = nang_luong + 1 WHERE id = :u"), {"u": uid})
        word = _word_for_question(db, q, options) if not is_skipped else None
        db.commit()
        return {"ket_qua": _feedback(q, options, answer, cut, word), "ket_thuc": finished, **path_view.energy_and_kn(db, uid)}
    except Exception:
        db.rollback()
        raise


def mark_solution_viewed(db: Session, luot_id: int, uid: int, cau_hoi_id: int) -> dict:
    """Ghi nhận `xem_loi_giai_luc = NOW()` khi học viên bấm xem đáp án/lời giải đối chiếu sau khi đã kiểm tra câu (AT45 — không ghi đè muc_goi_y)."""
    try:
        _lock(db, luot_id, uid)
        row = db.execute(
            text("""SELECT id, xac_nhan_luc, trang_thai_thao_tac
                    FROM cau_tra_loi WHERE luot_lam_id = :l AND cau_hoi_id = :q"""),
            {"l": luot_id, "q": cau_hoi_id},
        ).mappings().first()
        if row is None:
            raise RuleError("Câu hỏi không thuộc lượt này")
        if row["xac_nhan_luc"] is None or row["trang_thai_thao_tac"] == "bo_qua":
            raise ConflictError("Chỉ mở lời giải sau khi đã trả lời và kiểm tra câu hỏi")
        db.execute(
            text("UPDATE cau_tra_loi SET xem_loi_giai_luc = COALESCE(xem_loi_giai_luc, NOW()) WHERE id = :id"),
            {"id": int(row["id"])},
        )
        db.commit()
        return {"da_ghi_nhan": True}
    except Exception:
        db.rollback()
        raise


def abandon(db: Session, luot_id: int, uid: int) -> None:
    try:
        attempt = _lock(db, luot_id, uid)
        if attempt["trang_thai"] == "dang_lam":
            db.execute(text("UPDATE luot_lam SET trang_thai = 'da_bo' WHERE id = :id"), {"id": luot_id})
        db.commit()
    except Exception:
        db.rollback()
        raise
