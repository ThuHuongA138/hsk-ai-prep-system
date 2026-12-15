"""Chấm theo đáp án duyệt và phân tích kết quả khảo sát đầu vào (11 câu + Adaptive Retest)."""
import re

from sqlalchemy import text
from sqlalchemy.orm import Session

from app.integrations.ai import XIANG_JSON_SYSTEM_PROMPT, ai_ready, json_completion
from app.modules.common.service_errors import ConflictError, NotFoundError
from app.modules.grading import CHOICE_TYPES, correct_option_id, load_questions_by_ids
from app.modules.placement.services.adaptive_rules import (
    INTRO_REQUIRED_PLACEMENT_NOTE,
    QUOTA_BY_LEVEL,
    SKIP_PLACEMENT_NOTE,
    TOTAL_QUESTIONS,
    evaluate_placement_level,
)
from app.modules.placement.services.short_answer_grading import matches_variants
from app.modules.practice.services import path_view
from app.modules.practice.services.recommendation_rules import match_placement_review_lessons

ANALYSIS_TIMEOUT_SECONDS = 60
SKILL_VI = {"tu_vung": "Từ vựng", "doc": "Đọc hiểu", "nghe": "Nghe hiểu", "viet": "Viết & Dịch câu"}

def _claim_analysis(db: Session, luot_id: int) -> bool:
    """Giành quyền phân tích bằng CSDL (không bằng RAM): chỉ 1 yêu cầu chuyển được sang 'dang'.

    Khóa trong RAM mất khi khởi động lại và không dùng chung giữa nhiều tiến trình.
    Lượt 'dang' quá ANALYSIS_TIMEOUT_SECONDS coi như kẹt (tiến trình cũ đã chết) nên được giành lại.
    """
    claimed = db.execute(
        text("""
            UPDATE ket_qua_xep_cap_dau_vao
            SET trang_thai_phan_tich = 'dang', bat_dau_phan_tich_luc = NOW()
            WHERE luot_lam_id = :l AND trang_thai_phan_tich <> 'xong'
              AND (trang_thai_phan_tich <> 'dang' OR bat_dau_phan_tich_luc IS NULL
                   OR bat_dau_phan_tich_luc < NOW() - INTERVAL :lim SECOND)
        """),
        {"l": luot_id, "lim": ANALYSIS_TIMEOUT_SECONDS},
    ).rowcount
    db.commit()
    return bool(claimed)


def _grade_legacy_open_answer(q: dict, options: dict, student_text: str) -> tuple[float, str, str]:
    """Chấm câu mở của lượt cũ bằng đáp án đã lưu cùng câu hỏi."""
    reference = q.get("dich_nghia") or ""
    variants = [reference, *(o["noi_dung"] for o in options[q["id"]]["chap_nhan"])]
    if matches_variants(student_text, variants):
        return float(q["diem_toi_da"] or 10.0), "Khớp đáp án được chấp nhận.", reference
    return 0.0, "Câu trả lời chưa khớp đáp án được chấp nhận.", reference


def _load_attempt_bundle(db: Session, luot_id: int, uid: int) -> tuple[dict, dict, list[dict], dict, dict, dict]:
    attempt = db.execute(
        text("""
            SELECT id, nguoi_dung_id, trang_thai, bat_dau_luc, nop_luc
            FROM luot_lam
            WHERE id = :id AND loai_boc_cau = 'danh_gia_dau_vao'
        """),
        {"id": luot_id},
    ).mappings().first()
    if attempt is None or int(attempt["nguoi_dung_id"]) != uid:
        raise NotFoundError()
    if attempt["trang_thai"] != "da_nop":
        raise ConflictError("Bài đánh giá chưa nộp xong")

    kqdv = db.execute(
        text("SELECT * FROM ket_qua_xep_cap_dau_vao WHERE luot_lam_id = :l"),
        {"l": luot_id},
    ).mappings().first()
    if kqdv is None:
        db.execute(text("INSERT IGNORE INTO ket_qua_xep_cap_dau_vao (luot_lam_id, trang_thai_phan_tich) VALUES (:l, 'chua')"), {"l": luot_id})
        db.commit()
        kqdv = db.execute(text("SELECT * FROM ket_qua_xep_cap_dau_vao WHERE luot_lam_id = :l"), {"l": luot_id}).mappings().one()

    ans_rows = [
        dict(r)
        for r in db.execute(
            text("""
                SELECT a.id, a.cau_hoi_id, a.thu_tu, a.trang_thai_thao_tac,
                       a.phuong_an_chon_id, a.van_ban, a.thoi_gian_lam_giay, a.phien_ban_luu,
                       v.diem, v.nguon AS nguon_cham, v.phien_ban_luu AS cham_phien_ban_luu, v.nhan_xet, v.cau_sua, v.ly_do_sua
                FROM cau_tra_loi a
                LEFT JOIN v_ket_qua_hien_hanh v ON v.cau_tra_loi_id = a.id
                WHERE a.luot_lam_id = :l
                ORDER BY a.thu_tu
            """),
            {"l": luot_id},
        ).mappings().all()
    ]
    questions, options = load_questions_by_ids(db, [int(a["cau_hoi_id"]) for a in ans_rows])
    # Bổ sung nhom_kien_thuc_id và tên nhóm kiến thức cho các câu hỏi
    q_meta = {
        int(r["id"]): dict(r)
        for r in db.execute(
            text("""
                SELECT q.id, q.nhom_kien_thuc_id, q.tieu_chi_mo_ta, n.ten AS ten_nhom
                FROM cau_hoi q
                LEFT JOIN chu_diem_kien_thuc n ON n.id = q.nhom_kien_thuc_id
                WHERE q.id IN (SELECT cau_hoi_id FROM cau_tra_loi WHERE luot_lam_id = :l)
            """),
            {"l": luot_id},
        ).mappings().all()
    }
    for qid, meta in q_meta.items():
        if qid in questions:
            questions[qid].update(meta)

    levels = {
        int(r["id"]): dict(r)
        for r in db.execute(text("SELECT id, ma, ten, thu_tu FROM cap_do ORDER BY thu_tu")).mappings().all()
    }
    return dict(attempt), dict(kqdv), ans_rows, questions, options, levels


def _build_deterministic_insights(ans_rows: list[dict], questions: dict, levels: dict) -> list[dict]:
    """Sinh bộ nhận định sư phạm chuẩn xác kèm câu bằng chứng thật từ 11 câu làm bài (dự phòng hoặc bổ trợ AI)."""
    by_skill: dict[str, list[dict]] = {"tu_vung": [], "doc": [], "nghe": [], "viet": []}
    for a in ans_rows:
        q = questions[int(a["cau_hoi_id"])]
        pass_mark = float(q["nguong_dat"] or 6.0) if q["dang"] in ("viet_mo", "dich_cau") else 1.0
        dung = a["diem"] is not None and float(a["diem"]) >= pass_mark
        by_skill.setdefault(q["ky_nang"], []).append({
            "thu_tu": int(a["thu_tu"]),
            "trang_thai_thao_tac": a["trang_thai_thao_tac"],
            "dung": dung,
            "nhom_id": q.get("nhom_kien_thuc_id"),
            "ten_nhom": q.get("ten_nhom"),
            "cap_ten": levels.get(int(q["cap_do_id"]), {}).get("ten", "HSK"),
        })

    insights: list[dict] = []
    for skill in ("tu_vung", "doc", "nghe", "viet"):
        items = by_skill.get(skill, [])
        valid = [x for x in items if x["trang_thai_thao_tac"] != "loi_ky_thuat"]
        if not valid:
            continue
        right = [x for x in valid if x["trang_thai_thao_tac"] == "da_tra_loi" and x["dung"]]
        wrong_or_skip = [x for x in valid if x not in right]
        skill_name = SKILL_VI[skill]
        if len(right) == len(valid):
            caps = ", ".join(sorted({x["cap_ten"] for x in right}))
            insights.append({
                "ky_nang": skill,
                "nhom_kien_thuc_id": right[-1]["nhom_id"],
                "ten_nhom": right[-1]["ten_nhom"],
                "loai": "diem_manh",
                "noi_dung": f"Ở kỹ năng {skill_name}, bạn xử lý vững các câu thăm dò ({caps}).",
                "bang_chung": [x["thu_tu"] for x in right],
            })
        elif right and wrong_or_skip:
            weak = wrong_or_skip[0]
            topic = f" (nhóm {weak['ten_nhom']})" if weak["ten_nhom"] else ""
            insights.append({
                "ky_nang": skill,
                "nhom_kien_thuc_id": weak["nhom_id"],
                "ten_nhom": weak["ten_nhom"],
                "loai": "nhan_xet",
                "noi_dung": f"{skill_name}: bạn nắm được phần cơ bản nhưng còn lúng túng ở mức {weak['cap_ten']}{topic}.",
                "bang_chung": [x["thu_tu"] for x in valid],
            })
        else:
            weak = wrong_or_skip[0]
            topic = f" đặc biệt ở chủ điểm {weak['ten_nhom']}" if weak["ten_nhom"] else ""
            insights.append({
                "ky_nang": skill,
                "nhom_kien_thuc_id": weak["nhom_id"],
                "ten_nhom": weak["ten_nhom"],
                "loai": "diem_yeu",
                "noi_dung": f"{skill_name} là phần cần ưu tiên củng cố trước{topic}.",
                "bang_chung": [x["thu_tu"] for x in wrong_or_skip],
            })

    return insights


def _answer_display_pair(a: dict, q: dict, options: dict) -> tuple[str | None, str | None]:
    chosen_text = a["van_ban"]
    right_text = q["dich_nghia"] if q["dang"] == "dich_cau" else " / ".join(o["noi_dung"] for o in options[q["id"]]["chap_nhan"])
    if q["dang"] in CHOICE_TYPES:
        opts = options[q["id"]]["lua_chon"]
        chosen_opt = next((o for o in opts if o["id"] == a["phuong_an_chon_id"]), None)
        right_id = correct_option_id(q, options)
        right_opt = next((o for o in opts if o["id"] == right_id), None)
        chosen_text = (chosen_opt["noi_dung"] or "(hình)") if chosen_opt else None
        right_text = (right_opt["noi_dung"] or "(hình)") if right_opt else None
    return chosen_text, right_text


def _build_diagnostic_rubric(
    q: dict,
    lv_name: str,
    trang_thai: str,
    dung: bool | None,
    diem: float | None,
    max_score: float,
    rubric_meta: dict | None = None,
    ai_tag: str | None = None,
    ai_tip: str | None = None,
) -> dict:
    """Dựng hồ sơ chẩn đoán đa tiêu chí kiểu WriteMate AI (nhãn lỗi, điểm độ hiểu 0..100, 3 thanh tiêu chí và mẹo ghi nhớ)."""
    dang = q["dang"]
    kn = q["ky_nang"]
    pinyin_hint = f"Phiên âm: {q['pinyin']}." if q.get("pinyin") else ""
    meaning_hint = f"Nghĩa chuẩn: “{q['dich_nghia']}”." if q.get("dich_nghia") else ""

    if trang_thai == "loi_ky_thuat":
        return {
            "muc_danh_gia": "loi_ky_thuat",
            "nhan_chan_doan": "Loại trừ sự cố kỹ thuật",
            "diem_do_hieu": None,
            "tieu_chi": [],
            "meo_ghi_nho": "Câu gặp lỗi âm thanh/hình ảnh không tính vào điểm yếu của bạn.",
        }

    if dang in ("viet_mo", "dich_cau"):
        if trang_thai == "bo_qua":
            return {
                "muc_danh_gia": "chua_biet",
                "nhan_chan_doan": "Chưa biết từ vựng / mẫu câu",
                "diem_do_hieu": 0,
                "tieu_chi": [
                    {"ten": "Độ chính xác ý nghĩa", "diem": 0, "toi_da": 10},
                    {"ten": "Từ vựng & Ngữ cảnh", "diem": 0, "toi_da": 10},
                    {"ten": "Diễn đạt tự nhiên", "diem": 0, "toi_da": 10},
                ],
                "meo_ghi_nho": ai_tip or f"{pinyin_hint} {meaning_hint}".strip() or "Ghi nhớ cụm động từ và chủ ngữ chính của câu.",
            }
        sc = float(diem or 0.0)
        pct = max(0, min(100, round(100 * sc / max(1.0, max_score))))
        m = rubric_meta or {}
        base10 = max(1, round(pct / 10)) if sc > 0 else 0
        return {
            "muc_danh_gia": "vung" if dung else "can_cung_co",
            "nhan_chan_doan": ai_tag or m.get("nhan_loi") or ("Chuyển ngữ chuẩn xác" if dung else "Cần trau chuốt bản dịch"),
            "diem_do_hieu": pct,
            "tieu_chi": [
                {"ten": "Độ chính xác ý nghĩa", "diem": int(m.get("y_nghia", base10)), "toi_da": 10},
                {"ten": "Từ vựng & Ngữ cảnh", "diem": int(m.get("tu_vung", base10)), "toi_da": 10},
                {"ten": "Diễn đạt tự nhiên", "diem": int(m.get("dien_dat", max(base10, 2 if sc > 0 else 0))), "toi_da": 10},
            ],
            "meo_ghi_nho": ai_tip or (q.get("giai_thich") or f"Khi dịch câu {lv_name}, hãy xác định cụm thời gian/địa điểm trước động từ chính.").strip(),
        }

    # Các câu khách quan & sắp xếp từ (1..6, 8)
    criteria_names = {
        "tu_vung": ("Nhận diện mặt chữ Hán", "Độ chuẩn nghĩa từ vựng", f"Phản xạ từ vựng {lv_name}"),
        "doc": ("Nắm bắt từ khóa câu", "Liên kết ngữ cảnh đọc", f"Đọc hiểu cấu trúc {lv_name}"),
        "nghe": ("Nhận diện âm & thanh điệu", "Bắt từ khóa thông tin", f"Phản xạ nghe {lv_name}"),
        "viet": ("Trật tự Chủ – Vị – Tân", "Vị trí trạng ngữ / trợ từ", f"Cấu trúc câu {lv_name}"),
    }.get(kn, ("Nhận diện trọng tâm", "Áp dụng ngữ cảnh", f"Mức độ vững {lv_name}"))

    if trang_thai == "bo_qua":
        scores = (0, 0, 0)
        default_tag = {
            "tu_vung": "Chưa biết từ vựng này",
            "doc": "Chưa đọc hiểu được câu",
            "nghe": "Chưa bắt được âm nghe",
            "viet": "Chưa nắm quy tắc ghép câu",
        }.get(kn, "Chưa biết kiến thức này")
        pct = 0
        verdict = "chua_biet"
    elif dung:
        scores = (10, 10, 10)
        default_tag = {
            "tu_vung": "Nắm chắc từ vựng cốt lõi",
            "doc": "Đọc hiểu ngữ cảnh chính xác",
            "nghe": "Nghe bắt ý chuẩn xác",
            "viet": "Nắm vững trật tự ngữ pháp",
        }.get(kn, "Nắm vững kiến thức")
        pct = 100
        verdict = "vung"
    else:
        scores = (4, 3, 2) if dang == "sap_xep" else (4, 2, 3)
        default_tag = {
            "tu_vung": "Nhầm nghĩa từ vựng",
            "doc": "Lệch thông tin trọng tâm",
            "nghe": "Nhầm từ khóa khi nghe",
            "viet": "Sai trật tự ngữ pháp câu",
        }.get(kn, "Nhầm lẫn điểm kiến thức")
        pct = 30
        verdict = "can_cung_co"

    default_tip = (
        q.get("giai_thich")
        or (f"Quy tắc câu Hán ngữ: Chủ ngữ + Thời gian/Địa điểm + Động từ ({meaning_hint})" if dang == "sap_xep" else f"{pinyin_hint} {meaning_hint}".strip())
        or f"Ôn kỹ chủ điểm {q.get('ten_nhom') or SKILL_VI.get(kn, kn)} ở cấp {lv_name}."
    )

    return {
        "muc_danh_gia": verdict,
        "nhan_chan_doan": ai_tag or default_tag,
        "diem_do_hieu": pct,
        "tieu_chi": [
            {"ten": criteria_names[0], "diem": scores[0], "toi_da": 10},
            {"ten": criteria_names[1], "diem": scores[1], "toi_da": 10},
            {"ten": criteria_names[2], "diem": scores[2], "toi_da": 10},
        ],
        "meo_ghi_nho": (ai_tip or default_tip).strip()[:320],
    }


def _build_per_question_comprehension(
    ans_rows: list[dict],
    questions: dict,
    options: dict,
    levels: dict,
) -> dict[int, str]:
    """Giải thích từng câu dựa trên câu trả lời, trạng thái và đáp án đã lưu."""
    deterministic: dict[int, str] = {}

    for a in ans_rows:
        pos = int(a["thu_tu"])
        q = questions[int(a["cau_hoi_id"])]
        lv_name = levels.get(int(q["cap_do_id"]), {}).get("ten", "HSK")
        skill_label = SKILL_VI.get(q["ky_nang"], q["ky_nang"])
        topic = f" thuộc chủ điểm «{q['ten_nhom']}»" if q.get("ten_nhom") else ""
        chosen_text, right_text = _answer_display_pair(a, q, options)
        pass_mark = float(q["nguong_dat"] or 6.0) if q["dang"] in ("viet_mo", "dich_cau") else 1.0
        dung = a["diem"] is not None and float(a["diem"]) >= pass_mark

        if a["trang_thai_thao_tac"] == "loi_ky_thuat":
            deterministic[pos] = "Sự cố kỹ thuật âm thanh/hiển thị: câu này được loại trừ, không tính là chưa biết hay làm sai."
            continue

        if a["trang_thai_thao_tac"] == "bo_qua":
            # Ràng buộc cứng: Bỏ qua / để trống gửi luôn coi là Chưa biết
            deterministic[pos] = (
                f"Không biết (Đã bỏ qua): Bạn chưa nắm được từ vựng hoặc cấu trúc {skill_label.lower()} cấp {lv_name}{topic}. "
                f"Đáp án chuẩn của câu này là «{right_text or ''}»."
            )
            continue

        # Đã có câu trả lời thực tế -> phân tích độ hiểu
        if q["dang"] in ("viet_mo", "dich_cau") and a.get("nhan_xet"):
            deterministic[pos] = str(a["nhan_xet"])
        elif dung:
            meaning_hint = f" ({q['dich_nghia']})" if q.get("dich_nghia") and q["dang"] != "sap_xep" else ""
            deterministic[pos] = (
                f"Hiểu vững kiến thức {lv_name}: Bạn xác định chính xác «{chosen_text or right_text}»{meaning_hint}, "
                f"cho thấy nền tảng {skill_label.lower()}{topic} ở mức này đã chắc chắn."
            )
        else:
            explain = q.get("giai_thich") or (f"Nghĩa chuẩn: {q['dich_nghia']}." if q.get("dich_nghia") else "")
            deterministic[pos] = (
                f"Hiểu chưa trọn ({lv_name}): Bạn đưa ra đáp án «{chosen_text or '—'}», trong khi đáp án đúng là «{right_text or '—'}». "
                f"Điều này cho thấy bạn còn nhầm lẫn ở điểm kiến thức{topic}. {explain}".strip()
            )

    return deterministic


def _ask_ai_placement_analysis(
    ans_rows: list[dict],
    questions: dict,
    options: dict,
    levels: dict,
    eval_res: dict,
    start_lv: dict,
) -> dict[int, str]:
    """Lấy nhận xét của AI cho các câu sai hoặc bỏ qua trong cấp được xếp."""
    if not ans_rows or not ai_ready():
        return {}

    skill_vi = {"nghe": "Nghe", "doc": "Đọc", "tu_vung": "Từ vựng", "viet": "Viết"}
    locked_txt = ", ".join(skill_vi.get(s, s) for s in eval_res.get("ky_nang_khoa_vuot", [])) or "Không có"
    open_txt = ", ".join(skill_vi.get(s, s) for s in eval_res.get("ky_nang_mo_vuot", [])) or "Không có"
    retest_rows = [r for r in eval_res.get("retest_da_lam", []) if r["cap_thu_tu"] <= start_lv["thu_tu"]]
    retest_txt = (
        "; ".join(
            f"Retest HSK {r['cap_thu_tu']}: {r['dung']}/{r['tong']} ({'Đạt' if r['dat'] else 'Chưa đạt'})"
            for r in retest_rows
        )
        if retest_rows
        else "Không có"
    )

    lines = [
        f"Hệ thống đã xếp học viên vào lộ trình {start_lv['ten']}.",
        f"Kiểm tra xác nhận nền (Retest): {retest_txt}.",
        f"Kỹ năng MỞ nút Vượt chủ đề 10/10 tại {start_lv['ten']}: {open_txt}.",
        f"Kỹ năng KHÓA nút Vượt chủ đề 10/10 tại {start_lv['ten']}: {locked_txt}.",
        f"Chỉ nhận xét câu và kỹ năng trong {start_lv['ten']}. Không nêu tổng điểm hoặc điểm trên thang 29.",
    ]
    wrong_positions = set()
    for a in ans_rows:
        q = questions[int(a["cau_hoi_id"])]
        if levels.get(q["cap_do_id"], {}).get("thu_tu") != start_lv["thu_tu"]:
            continue
        if start_lv["thu_tu"] == 1 and q["ky_nang"] == "viet":
            continue
        chosen_text, right_text = _answer_display_pair(a, q, options)
        pass_mark = float(q["nguong_dat"] or 6.0) if q["dang"] in ("viet_mo", "dich_cau") else 1.0
        dung = a["diem"] is not None and float(a["diem"]) >= pass_mark
        tt = a["trang_thai_thao_tac"]
        if tt == "bo_qua" or (tt == "da_tra_loi" and not dung):
            wrong_positions.add(int(a["thu_tu"]))
        status_txt = "Lỗi kỹ thuật" if tt == "loi_ky_thuat" else ("Bỏ qua" if tt == "bo_qua" else ("Đúng" if dung else "Sai"))
        lines.append(
            f"- Câu {a['thu_tu']} ({SKILL_VI.get(q['ky_nang'], q['ky_nang'])} · {q['dang']}): "
            f"{status_txt} | Đề: {q.get('noi_dung') or '(Nghe)'} | Trả lời: {chosen_text or 'trống'} | Chuẩn: {right_text or ''}"
        )

    lines += [
        "Hãy viết bằng tiếng Việt tự nhiên, xưng 'bạn', chỉ trả JSON hợp lệ:",
        '{"giai_thich_cau": {"<so_thu_tu_cau_sai_hoac_bo_qua>": "1 câu giải thích ngắn vì sao sai và mẹo nhớ"}}',
    ]
    raw = json_completion(XIANG_JSON_SYSTEM_PROMPT, "\n".join(lines))
    if not isinstance(raw, dict):
        return {}
    q_notes: dict[int, str] = {}
    raw_q = raw.get("giai_thich_cau")
    if isinstance(raw_q, dict):
        for k, v in raw_q.items():
            if str(k).isdigit() and int(k) in wrong_positions and isinstance(v, str) and v.strip():
                q_notes[int(k)] = v.strip()[:360]
    return q_notes


def analyze_placement(db: Session, luot_id: int, uid: int) -> dict:
    """Chấm các câu mở của lượt cũ và tổng hợp kết quả khảo sát."""
    attempt, kqdv, ans_rows, questions, options, levels = _load_attempt_bundle(db, luot_id, uid)
    if kqdv["trang_thai_phan_tich"] == "xong":
        db.rollback()
        return get_placement_result(db, luot_id, uid)

    if not _claim_analysis(db, luot_id):
        return get_placement_result(db, luot_id, uid)  # yêu cầu khác đang phân tích lượt này

    try:

        # Đề mới đã chấm khi gửi từng câu. Chỉ cần xử lý câu mở của lượt cũ.
        for a in ans_rows:
            q = questions[int(a["cau_hoi_id"])]
            if q["dang"] not in ("viet_mo", "dich_cau"):
                continue
            if a["trang_thai_thao_tac"] != "da_tra_loi" or not a["van_ban"]:
                continue
            if a["diem"] is not None and a["cham_phien_ban_luu"] == a["phien_ban_luu"] and a["nguon_cham"] != "ai":
                continue  # Dùng lại điểm đã chấm cho cùng phiên bản câu trả lời!

            score, nhan_xet, cau_sua = _grade_legacy_open_answer(q, options, a["van_ban"])
            ly_do = "" if score else "Đối chiếu đáp án được chấp nhận."
            next_lan = int(db.execute(
                text("SELECT COALESCE(MAX(lan), 0) + 1 FROM ket_qua_cham_cau_tra_loi WHERE cau_tra_loi_id = :id"),
                {"id": a["id"]},
            ).scalar_one())
            db.execute(
                text("""
                    INSERT INTO ket_qua_cham_cau_tra_loi (cau_tra_loi_id, lan, nguon, trang_thai, phien_ban_luu, diem, nhan_xet, cau_sua, ly_do_sua)
                    VALUES (:id, :lan, 'code', 'hoan_tat', :pbl, :d, :nx, :cs, :ld)
                """),
                {
                    "id": a["id"], "lan": next_lan,
                    "pbl": int(a["phien_ban_luu"]), "d": score,
                    "nx": nhan_xet, "cs": cau_sua, "ld": ly_do,
                },
            )
            db.commit()
            a["diem"] = score
            a["nhan_xet"] = nhan_xet
            a["cau_sua"] = cau_sua
            a["ly_do_sua"] = ly_do

        # Bước 2: Tính cấp bắt đầu đề xuất + ghi chú giới hạn dữ liệu (nếu có bỏ qua / lỗi kỹ thuật / cấp dự phòng)
        outcomes_for_level = []
        limit_notes: list[str] = []
        tech_cnt = 0
        for a in ans_rows:
            q = questions[int(a["cau_hoi_id"])]
            pass_mark = float(q["nguong_dat"] or 6.0) if q["dang"] in ("viet_mo", "dich_cau") else 1.0
            dung = a["diem"] is not None and float(a["diem"]) >= pass_mark
            actual_lv = levels.get(int(q["cap_do_id"]), {"thu_tu": 1, "ten": "HSK 1"})
            if a["trang_thai_thao_tac"] == "loi_ky_thuat":
                tech_cnt += 1
            outcomes_for_level.append({
                "ky_nang": q["ky_nang"],
                "thu_tu": int(a["thu_tu"]),
                "trang_thai_thao_tac": a["trang_thai_thao_tac"],
                "dung": dung,
                "cap_thuc_te_thu_tu": actual_lv["thu_tu"],
            })

        if tech_cnt:
            limit_notes.insert(0, f"Có {tech_cnt} câu gặp sự cố kỹ thuật âm thanh/hình ảnh (đã loại trừ khỏi đánh giá lỗi kiến thức).")
        levels_by_order = {lv["thu_tu"]: lv for lv in levels.values()}
        eval_res = evaluate_placement_level(outcomes_for_level, skipped_survey=len(outcomes_for_level) == 0)
        proposed_order = int(eval_res["cap_de_xuat_thu_tu"])
        start_lv = levels_by_order.get(proposed_order) or next(iter(levels.values()))

        missing_per_q = [
            a for a in ans_rows
            if not (a.get("nhan_xet") or "").strip()
            or a.get("nhan_xet") in ("Bạn đã bỏ qua câu dịch này.", "Bạn đã bỏ qua câu này.")
        ]
        per_question_notes = (
            _build_per_question_comprehension(missing_per_q, questions, options, levels) if missing_per_q else {}
        )

        # Gọi AI ngoài giao dịch đọc để giải thích từng câu sai.
        db.rollback()
        ai_q_notes = _ask_ai_placement_analysis(
            ans_rows, questions, options, levels, eval_res, start_lv
        )
        for pos, ai_note in ai_q_notes.items():
            if ai_note:
                per_question_notes[pos] = ai_note

        # Lưu nhận xét từng câu và cấp xếp lớp trong một giao dịch.
        for a in missing_per_q:
            pos = int(a["thu_tu"])
            note_txt = per_question_notes.get(pos)
            if not note_txt:
                continue
            q = questions[int(a["cau_hoi_id"])]
            if q["dang"] in ("viet_mo", "dich_cau") and a["trang_thai_thao_tac"] == "da_tra_loi":
                continue
            has_kqc = db.execute(
                text("SELECT id FROM ket_qua_cham_cau_tra_loi WHERE cau_tra_loi_id = :id ORDER BY lan DESC LIMIT 1"),
                {"id": a["id"]},
            ).scalar_one_or_none()
            if has_kqc:
                db.execute(
                    text("UPDATE ket_qua_cham_cau_tra_loi SET nhan_xet = :nx WHERE id = :kid"),
                    {"nx": note_txt, "kid": int(has_kqc)},
                )

        ghi_chu = " ".join(limit_notes)[:1000]
        db.execute(
            text("""
                UPDATE ket_qua_xep_cap_dau_vao
                SET trang_thai_phan_tich = 'xong',
                    hoan_tat_phan_tich_luc = NOW(),
                    cap_de_xuat_id = :cap,
                    ghi_chu_gioi_han = :gc
                WHERE luot_lam_id = :l
            """),
            {"cap": start_lv["id"], "gc": ghi_chu, "l": luot_id},
        )

        db.execute(text("UPDATE luot_lam SET goi_y_luc = NOW() WHERE id = :l"), {"l": luot_id})
        db.commit()
    except Exception:
        db.rollback()
        db.execute(
            text("UPDATE ket_qua_xep_cap_dau_vao SET trang_thai_phan_tich = 'loi' WHERE luot_lam_id = :l"),
            {"l": luot_id},
        )
        db.commit()
        raise

    return get_placement_result(db, luot_id, uid)


def get_placement_result(db: Session, luot_id: int, uid: int) -> dict:
    """Đọc màn hình kết quả Đánh giá đầu vào tách bạch rõ 4 phần + chỉ số tiêu chí kiểu WriteMate (AT09, AT35, AT37)."""
    attempt, kqdv, ans_rows, questions, options, levels = _load_attempt_bundle(db, luot_id, uid)

    # Tự động chuyển trạng thái 'dang' quá 60 giây thành 'loi' để hiện nút Thử lại (AT35)
    status = kqdv["trang_thai_phan_tich"]
    if status == "dang" and kqdv["bat_dau_phan_tich_luc"] is not None:
        expired = db.execute(
            text("SELECT TIMESTAMPDIFF(SECOND, :t, NOW()) > :lim"),
            {"t": kqdv["bat_dau_phan_tich_luc"], "lim": ANALYSIS_TIMEOUT_SECONDS},
        ).scalar_one()
        if expired:
            db.execute(text("UPDATE ket_qua_xep_cap_dau_vao SET trang_thai_phan_tich = 'loi' WHERE luot_lam_id = :l"), {"l": luot_id})
            db.commit()
            status = "loi"

    # Phần chi tiết 11 câu kèm thống kê số câu đúng theo từng cấp HSK 1–4 và lý do xếp cấp
    evidence_items = []
    outcomes_for_level = []
    skill_stats = {sk: {"ky_nang": sk, "ten_ky_nang": SKILL_VI[sk], "dung": 0, "tong": 0, "bo_qua": 0} for sk in ("tu_vung", "doc", "nghe", "viet")}

    for a in ans_rows:
        q = questions[int(a["cau_hoi_id"])]
        lv_obj = levels.get(int(q["cap_do_id"]), {"thu_tu": 1, "ten": "HSK 1"})
        lv_name = lv_obj.get("ten", "HSK")
        max_sc = float(q["diem_toi_da"]) if q["diem_toi_da"] is not None else (10.0 if q["dang"] in ("viet_mo", "dich_cau") else 1.0)
        pass_mark = float(q["nguong_dat"] or 6.0) if q["dang"] in ("viet_mo", "dich_cau") else 1.0
        diem_val = float(a["diem"]) if a["diem"] is not None else None
        dung = diem_val is not None and diem_val >= pass_mark
        chosen_text, right_text = _answer_display_pair(a, q, options)
        nguon_cham = a.get("nguon_cham") or "code"
        outcomes_for_level.append({
            "ky_nang": q["ky_nang"],
            "thu_tu": int(a["thu_tu"]),
            "trang_thai_thao_tac": a["trang_thai_thao_tac"],
            "dung": dung,
            "cap_thuc_te_thu_tu": int(lv_obj.get("thu_tu") or 1),
        })
        diag = _build_diagnostic_rubric(
            q,
            lv_name,
            a["trang_thai_thao_tac"],
            None if a["trang_thai_thao_tac"] == "loi_ky_thuat" else dung,
            diem_val,
            max_sc,
            ai_tip=a.get("ly_do_sua") or None,
        )
        if a["trang_thai_thao_tac"] != "loi_ky_thuat" and q["ky_nang"] in skill_stats:
            st_sk = skill_stats[q["ky_nang"]]
            st_sk["tong"] += 1
            if a["trang_thai_thao_tac"] == "bo_qua":
                st_sk["bo_qua"] += 1
            elif dung:
                st_sk["dung"] += 1

        evidence_items.append({
            "thu_tu": int(a["thu_tu"]),
            "cau_hoi_id": int(a["cau_hoi_id"]),
            "la_retest": int(a["thu_tu"]) > TOTAL_QUESTIONS,
            "ky_nang": q["ky_nang"],
            "ten_ky_nang": SKILL_VI.get(q["ky_nang"], q["ky_nang"]),
            "dang": q["dang"],
            "cap": lv_name,
            "cap_thu_tu": int(lv_obj.get("thu_tu") or 1),
            "nhom_kien_thuc": q.get("ten_nhom"),
            "nhom_kien_thuc_id": q.get("nhom_kien_thuc_id"),
            "tu_vung_id": q.get("tu_vung_id"),
            "tu_bat_buoc": q.get("tu_bat_buoc"),
            "noi_dung": q["noi_dung"],
            "cau_hoi_ngan": q.get("goi_y") if q["dang"] == "dien_chu" else None,
            "pinyin": q["pinyin"],
            "loi_nghe": q["loi_nghe"],
            "dich_nghia": q["dich_nghia"],
            "trang_thai_thao_tac": a["trang_thai_thao_tac"],
            "tra_loi": chosen_text,
            "dap_an_dung": right_text,
            "dung": None if a["trang_thai_thao_tac"] == "loi_ky_thuat" else dung,
            "nguon_cham": nguon_cham,
            "diem": diem_val,
            "diem_toi_da": max_sc,
            "thoi_gian_lam_giay": a["thoi_gian_lam_giay"],
            "nhan_xet": a["nhan_xet"],
            "phan_tich_ai": a["nhan_xet"],
            "cau_sua": a["cau_sua"],
            "ly_do_sua": a["ly_do_sua"],
            "giai_thich": q["giai_thich"],
            **diag,
        })

    is_beginner_track = len(evidence_items) == 0
    eval_res = evaluate_placement_level(outcomes_for_level, skipped_survey=is_beginner_track)
    levels_by_order = {int(lv["thu_tu"]): lv for lv in levels.values()}
    thong_ke_theo_cap = []
    for ord_no in (1, 2, 3, 4):
        lv_meta = levels_by_order.get(ord_no, {"id": ord_no, "ma": f"HSK{ord_no}", "ten": f"HSK {ord_no}", "thu_tu": ord_no})
        d_cnt = int(eval_res["dung_theo_cap"][ord_no])
        t_cnt = int(eval_res["tong_theo_cap"][ord_no])
        sk_cnt = int(eval_res["bo_qua_theo_cap"][ord_no])
        thong_ke_theo_cap.append({
            "cap_do_id": lv_meta["id"],
            "ma": lv_meta["ma"],
            "ten_cap": lv_meta["ten"],
            "thu_tu": ord_no,
            "dung": d_cnt,
            "tong": t_cnt,
            "bo_qua": sk_cnt,
            "phan_tram": round(100 * d_cnt / t_cnt) if t_cnt > 0 else 0,
            "dat_nguong": bool(eval_res["dat_theo_cap"][ord_no]),
            "nguong_can": eval_res["nguong_theo_cap"][ord_no],
        })

    ky_nang_thong_ke = [
        {
            **v,
            "phan_tram": round(100 * v["dung"] / v["tong"]) if v["tong"] > 0 else 0,
        }
        for v in skill_stats.values()
    ]

    # Kết quả chi tiết theo cấp đã xếp, kể cả dữ liệu cũ có nhận định lưu từ nhiều cấp.
    lv_list = path_view.levels(db)
    cap_de_xuat = levels.get(int(kqdv["cap_de_xuat_id"] or 0))
    if cap_de_xuat is None and status == "xong":
        cap_de_xuat = next((level for level in lv_list if level["thu_tu"] == 1), None)
    cap_order = int(cap_de_xuat["thu_tu"]) if cap_de_xuat else 1
    review_items = [c for c in evidence_items if c["cap_thu_tu"] == cap_order
                    and path_view.START_ORDER.get(c["ky_nang"], cap_order + 1) <= cap_order
                    and c["trang_thai_thao_tac"] != "loi_ky_thuat"]
    main_review_items = [c for c in review_items if not c["la_retest"]]
    all_correct_at_level = len(main_review_items) == QUOTA_BY_LEVEL.get(cap_order) and all(c["dung"] for c in main_review_items)
    review_positions = {c["thu_tu"] for c in review_items}
    scoped_answers = [a for a in ans_rows if int(a["thu_tu"]) in review_positions]
    nhan_dinh = [
        {**ins, "thu_tu": i}
        for i, ins in enumerate(_build_deterministic_insights(scoped_answers, questions, levels), start=1)
    ]

    # Phần 3: Bài ôn đang mở ở cấp được xếp, cùng nhóm với câu cần xem lại.
    bai_de_xuat = []
    if status == "xong" and cap_de_xuat and any(c["dung"] is False and c["nhom_kien_thuc_id"] for c in review_items):
        from app.modules.practice.services.competency_service import _collect_open_candidate_lessons

        candidates = _collect_open_candidate_lessons(db, uid, lv_list)
        bai_de_xuat = match_placement_review_lessons(review_items, candidates, cap_de_xuat["id"])

    # Phần 4: Danh sách cấp hiện đã mở theo từng kỹ năng + mục tiêu HSK của học viên
    cap_da_mo = []
    for skill in ("tu_vung", "nghe", "doc", "viet"):
        sk_lvs = path_view.skill_levels(db, skill)
        opened = path_view.opened_levels(db, uid, skill, sk_lvs)
        open_names = [l["ten"] for l in sk_lvs if path_view.level_open(l, skill, opened)]
        cap_da_mo.append({"ky_nang": skill, "ten_ky_nang": SKILL_VI[skill], "cac_cap_da_mo": open_names})

    user_goal = db.execute(
        text("SELECT ks_cap_muc_tieu_id FROM nguoi_dung WHERE id = :u"),
        {"u": uid},
    ).mappings().one()
    db.rollback()

    right_count = sum(1 for c in evidence_items if c["dung"] is True)
    valid_count = sum(1 for c in evidence_items if c["trang_thai_thao_tac"] != "loi_ky_thuat")

    recorded_note = kqdv["ghi_chu_gioi_han"] or ""
    is_skipped_survey = is_beginner_track and SKIP_PLACEMENT_NOTE in recorded_note
    cap_name = cap_de_xuat["ten"] if cap_de_xuat else "HSK 1"
    ly_do_xep_cap = f"Bạn được xếp vào lộ trình {cap_name}."
    if review_items:
        correct_at_level = sum(c["dung"] is True for c in review_items)
        ly_do_xep_cap += f" Trong các câu ở cấp này, bạn làm đúng {correct_at_level}/{len(review_items)} câu."
    elif is_skipped_survey:
        ly_do_xep_cap = "Bạn chọn bỏ qua khảo sát và bắt đầu Ôn luyện từ HSK 1."
    elif not is_beginner_track:
        ly_do_xep_cap += " Chưa có câu hợp lệ ở cấp này để nhận xét."
    return {
        "luot_id": luot_id,
        "nop_luc": attempt["nop_luc"],
        "trang_thai_phan_tich": status,
        "ghi_chu_gioi_han": re.sub(
            r"Độ chắc chắn của kết quả khảo sát:[^.]*\.( Bạn cứ học 3 bài đầu[^.]*\.)?\s*"
            r"|Bạn đã bỏ qua \d+/\d+ câu nên độ chính xác của đánh giá ban đầu có giới hạn\.\s*", "",
            recorded_note.removeprefix(INTRO_REQUIRED_PLACEMENT_NOTE).removeprefix(SKIP_PLACEMENT_NOTE)
        ).strip() or None,
        "bo_qua_khao_sat": is_skipped_survey,
        "bo_qua_cap_cao": any(c["cap_thu_tu"] > cap_order and c["trang_thai_thao_tac"] == "bo_qua" for c in evidence_items),
        "dat_het_cau_trong_cap": all_correct_at_level,
        "tong_quan_diem": {
            "so_cau_dung": right_count,
            "so_cau_hop_le": valid_count,
            "tong_so_cau": len(evidence_items),
            "tong_diem": eval_res.get("tong_diem", 0),
            "diem_toi_da": eval_res.get("diem_toi_da", 29),
        },
        "retest_da_lam": eval_res.get("retest_da_lam", []),
        "ky_nang_khoa_vuot": eval_res.get("ky_nang_khoa_vuot", []),
        "ky_nang_mo_vuot": eval_res.get("ky_nang_mo_vuot", []),
        "ai_giai_thich": ly_do_xep_cap,
        "thong_ke_theo_cap": [] if is_beginner_track else thong_ke_theo_cap,
        "ly_do_xep_cap": ly_do_xep_cap,
        "phan_1_nhan_dinh": nhan_dinh,
        "phan_2_cap_de_xuat": {
            "cap_do": cap_de_xuat,
            "ly_do_xep_cap": ly_do_xep_cap,
            "tuyen_bo": ly_do_xep_cap,
            "kiem_tra_mo_cap": [],
        },
        "phan_3_bai_nen_hoc": bai_de_xuat,
        "phan_4_cap_da_mo": cap_da_mo,
        "muc_tieu_hien_tai": {
            "cap_muc_tieu_id": user_goal["ks_cap_muc_tieu_id"],
            "danh_sach_cap": lv_list,
        },
        "ky_nang_thong_ke": [] if is_beginner_track else ky_nang_thong_ke,
        "chi_tiet_11_cau": evidence_items,
        "chi_tiet_10_cau": evidence_items,
        "chi_tiet_8_cau": evidence_items,
    }
