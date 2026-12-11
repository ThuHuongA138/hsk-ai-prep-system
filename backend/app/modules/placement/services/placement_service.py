"""Điều phối phiên Đánh giá trình độ đầu vào 11 câu + Adaptive Retest 4 câu + Bỏ qua khảo sát.

- Vai trò:
  1) Kiểm tra cổng phân luồng (`entry_gate`); học viên cũ đã có tiến độ học thật không bị ép khảo sát.
  2) Cho phép "Bỏ qua khảo sát — Bắt đầu từ con số 0" vào thẳng HSK 1 với toàn bộ nút Vượt bị khóa (`skip_placement`).
  3) Mở/khôi phục phiên 11 câu cố định (2 HSK 1, 3 HSK 2, 3 HSK 3, 3 HSK 4) theo đúng thứ tự (`start_placement`, `get_session`).
  4) Lưu câu trả lời / Bỏ qua từng câu, chấm code ngay, và tự động nối thêm 4 câu Adaptive Retest khi phát hiện
     cấp nền < targetLevel có 0 câu đúng (`submit_step`, `report_broken_audio`).
  5) Dựng ngữ cảnh câu hỏi cho nút Hỏi Xiang trên màn hình kết quả (`placement_question_context`).
"""
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.modules.common.service_errors import ConflictError, NotFoundError, RuleError
from app.modules.grading import (
    CHOICE_TYPES,
    OBJECTIVE_TYPES,
    correct_option_id,
    displayed_choice_labels,
    is_correct,
    load_questions_by_ids,
    shuffle_choice_options,
    student_stem,
)
from app.modules.placement.services.adaptive_rules import (
    PLACEMENT_QUESTION_TYPES,
    SKIP_PLACEMENT_NOTE,
    TOTAL_QUESTIONS,
    evaluate_placement_level,
    select_fixed_paper_questions,
    select_retest_questions,
)
from app.modules.placement.services.short_answer_grading import matches_variants
from app.storage.static_media import UPLOADS_DIR


def _levels_by_order(db: Session) -> dict[int, dict]:
    rows = db.execute(
        text("SELECT id, ma, ten, thu_tu FROM cap_do WHERE trang_thai = 'da_dang' ORDER BY thu_tu")
    ).mappings().all()
    return {int(r["thu_tu"]): dict(r) for r in rows}


def _levels_by_id(db: Session) -> dict[int, dict]:
    rows = db.execute(text("SELECT id, ma, ten, thu_tu FROM cap_do ORDER BY thu_tu")).mappings().all()
    return {int(r["id"]): dict(r) for r in rows}


def has_learning_progress(db: Session, uid: int) -> bool:
    """Ưu tiên 1: Học viên đã có ít nhất 1 lượt học/ôn/vượt/thi thử hợp lệ (không tính đánh giá đầu vào)."""
    row = db.execute(
        text("""
            SELECT 1
            FROM luot_lam l
            LEFT JOIN noi_dung_luyen_thi b ON b.id = l.bo_de_id
            WHERE l.nguoi_dung_id = :u
              AND l.trang_thai = 'da_nop'
              AND COALESCE(l.loai_boc_cau, '') <> 'danh_gia_dau_vao'
              AND (
                b.loai IN ('bai', 'cuoi_chu_de')
                OR l.ap_dung_luc IS NOT NULL
                OR l.loai_boc_cau IN ('so_tay', 'on_ho_tro')
                OR EXISTS (
                    SELECT 1 FROM cau_tra_loi a
                    WHERE a.luot_lam_id = l.id AND a.trang_thai_thao_tac = 'da_tra_loi'
                )
              )
            LIMIT 1
        """),
        {"u": uid},
    ).first()
    return row is not None


def entry_gate(db: Session, uid: int) -> dict:
    """Cổng phân luồng đầu vào cho Học viên:
    - Học viên cũ đã có tiến độ học thật (`has_progress`): không ép làm khảo sát, tiếp tục học bình thường.
    - Học viên mới chưa hoàn tất khảo sát: dẫn vào trang khảo sát / trang kết quả đang chấm.
    - Đã hoàn tất khảo sát ('xong') hoặc chọn Bỏ qua khảo sát: mở hệ thống theo cấp được xếp.
    """
    open_luot_id = db.execute(
        text("""
            SELECT id FROM luot_lam
            WHERE nguoi_dung_id = :u AND loai_boc_cau = 'danh_gia_dau_vao' AND trang_thai = 'dang_lam'
            ORDER BY id DESC LIMIT 1
        """),
        {"u": uid},
    ).scalar_one_or_none()

    latest_done = db.execute(
        text("""
            SELECT l.id AS luot_id, l.nop_luc,
                   COALESCE(k.trang_thai_phan_tich, 'chua') AS trang_thai_phan_tich,
                   k.cap_de_xuat_id, cd.ten AS ten_cap_de_xuat
            FROM luot_lam l
            LEFT JOIN ket_qua_xep_cap_dau_vao k ON k.luot_lam_id = l.id
            LEFT JOIN cap_do cd ON cd.id = k.cap_de_xuat_id
            WHERE l.nguoi_dung_id = :u AND l.loai_boc_cau = 'danh_gia_dau_vao' AND l.trang_thai = 'da_nop'
            ORDER BY l.id DESC LIMIT 1
        """),
        {"u": uid},
    ).mappings().first()

    target_row = db.execute(
        text("SELECT ks_cap_muc_tieu_id FROM nguoi_dung WHERE id = :u"),
        {"u": uid},
    ).mappings().first()
    cap_muc_tieu_id = target_row["ks_cap_muc_tieu_id"] if target_row else None

    has_progress = has_learning_progress(db, uid)

    if latest_done:
        st = latest_done["trang_thai_phan_tich"]
        is_completed = st == "xong"
        redirect = None if is_completed or has_progress else f"/danh-gia-dau-vao/ket-qua/{int(latest_done['luot_id'])}"
        return {
            "uu_tien": 1 if is_completed else 2,
            "da_danh_gia_xong": is_completed,
            "tu_dong_chuyen_huong": redirect,
            "da_co_tien_do": is_completed or has_progress,
            "luot_dang_lam_id": None,
            "ket_qua_gan_nhat": dict(latest_done),
            "cap_muc_tieu_id": cap_muc_tieu_id,
        }

    if open_luot_id:
        return {
            "uu_tien": 3,
            "da_danh_gia_xong": False,
            "tu_dong_chuyen_huong": None if has_progress else f"/danh-gia-dau-vao/lam-bai/{int(open_luot_id)}",
            "da_co_tien_do": has_progress,
            "luot_dang_lam_id": int(open_luot_id),
            "ket_qua_gan_nhat": None,
            "cap_muc_tieu_id": cap_muc_tieu_id,
        }

    return {
        "uu_tien": 4,
        "da_danh_gia_xong": False,
        "tu_dong_chuyen_huong": None if has_progress else "/danh-gia-dau-vao",
        "da_co_tien_do": has_progress,
        "luot_dang_lam_id": None,
        "ket_qua_gan_nhat": None,
        "cap_muc_tieu_id": cap_muc_tieu_id,
    }


def require_placement_done(db: Session, uid: int) -> None:
    """Chặn ở backend việc bắt đầu bài ôn / vượt chủ đề / Bắt đầu cấp / Thi thử khi cổng khảo sát còn bắt buộc."""
    gate = entry_gate(db, uid)
    if gate.get("tu_dong_chuyen_huong"):
        raise ConflictError("Bạn cần hoàn thành hoặc chọn Bỏ qua bài Đánh giá trình độ đầu vào trước khi bắt đầu học.")


def _load_placement_candidates(db: Session) -> list[dict]:
    type_list = ", ".join(f"'{t}'" for t in PLACEMENT_QUESTION_TYPES)
    rows = db.execute(
        text(f"""
            SELECT q.id, q.ma_goc_id, q.cap_do_id, q.dang, q.ky_nang, q.tep_audio, c.thu_tu AS cap_thu_tu
            FROM cau_hoi q
            JOIN cap_do c ON c.id = q.cap_do_id
            WHERE q.trang_thai = 'da_dang'
              AND q.dung_dau_vao = 1
              AND q.cau_cha_id IS NULL
              AND c.trang_thai = 'da_dang'
              AND q.dang IN ({type_list})
            ORDER BY c.thu_tu ASC, q.ma_goc_id ASC, q.id ASC
        """)
    ).mappings().all()
    return [dict(r) for r in rows]


def _load_fixed_paper(db: Session) -> list[dict]:
    """Đọc bộ 11 câu tự luận cố định đã duyệt (2 HSK 1, 3 HSK 2, 3 HSK 3, 3 HSK 4) theo thứ tự cố định."""
    candidates = _load_placement_candidates(db)
    if len(candidates) < TOTAL_QUESTIONS or not {"nghe", "doc", "viet"}.issubset(row["ky_nang"] for row in candidates):
        raise RuleError("Cần cấu hình đủ 11 câu khảo sát cố định gồm Nghe, Đọc/Từ vựng và Viết.")
    try:
        paper = select_fixed_paper_questions(candidates)
    except ValueError as exc:
        raise RuleError(str(exc)) from exc
    if any(row["ky_nang"] == "nghe" and not row["tep_audio"] for row in paper):
        raise RuleError("Đề khảo sát thiếu tệp âm thanh cho câu Nghe.")
    return paper


def _load_retest_paper(db: Session, level_order: int, exclude_ids: set[int]) -> list[dict]:
    """Đọc 4 câu Retest của cấp `level_order` (1..3), không trùng các câu đã làm."""
    candidates = _load_placement_candidates(db)
    picked = select_retest_questions(candidates, level_order, exclude_ids=exclude_ids)
    if any(row["ky_nang"] == "nghe" and not row["tep_audio"] for row in picked):
        raise RuleError(f"Bộ câu Retest HSK {level_order} thiếu tệp âm thanh cho câu Nghe.")
    return picked


def skip_placement(db: Session, uid: int) -> int:
    """Bỏ qua khảo sát — Bắt đầu từ con số 0: vào thẳng HSK 1 và khóa toàn bộ nút Vượt 10/10."""
    try:
        db.execute(text("SELECT id FROM nguoi_dung WHERE id = :u FOR UPDATE"), {"u": uid})
        already_done = db.execute(
            text("""
                SELECT id FROM luot_lam
                WHERE nguoi_dung_id = :u AND loai_boc_cau = 'danh_gia_dau_vao' AND trang_thai = 'da_nop'
                LIMIT 1
            """),
            {"u": uid},
        ).scalar_one_or_none()
        if already_done:
            db.commit()
            return int(already_done)

        lv_map = _levels_by_order(db)
        hsk1 = lv_map.get(1)
        if not hsk1:
            raise RuleError("Chưa có cấp độ HSK 1 được xuất bản")

        db.execute(
            text("""
                UPDATE luot_lam SET trang_thai = 'da_bo'
                WHERE nguoi_dung_id = :u AND loai_boc_cau = 'danh_gia_dau_vao' AND trang_thai = 'dang_lam'
            """),
            {"u": uid},
        )
        res = db.execute(
            text("""
                INSERT INTO luot_lam (nguoi_dung_id, loai_boc_cau, trang_thai, nop_luc, ly_do_nop, vi_tri_hien_tai, goi_y_luc)
                VALUES (:u, 'danh_gia_dau_vao', 'da_nop', NOW(), 'nop_tay', 0, NOW())
            """),
            {"u": uid},
        )
        luot_id = int(res.lastrowid)
        db.execute(
            text("""
                INSERT INTO ket_qua_xep_cap_dau_vao (
                    luot_lam_id, trang_thai_phan_tich, bat_dau_phan_tich_luc, hoan_tat_phan_tich_luc,
                    cap_de_xuat_id, ghi_chu_gioi_han
                )
                VALUES (:l, 'xong', NOW(), NOW(), :cap, :gc)
            """),
            {"l": luot_id, "cap": int(hsk1["id"]), "gc": SKIP_PLACEMENT_NOTE},
        )
        db.commit()
        return luot_id
    except Exception:
        db.rollback()
        raise


def start_placement(db: Session, uid: int) -> int:
    """Mở phiên khảo sát đầu vào 11 câu cố định (mọi học viên nhận cùng bộ 11 câu theo cùng thứ tự 1..11)."""
    try:
        db.execute(text("SELECT id FROM nguoi_dung WHERE id = :u FOR UPDATE"), {"u": uid})
        already_done = db.execute(
            text("""
                SELECT id FROM luot_lam
                WHERE nguoi_dung_id = :u AND loai_boc_cau = 'danh_gia_dau_vao' AND trang_thai = 'da_nop'
                LIMIT 1
            """),
            {"u": uid},
        ).scalar_one_or_none()
        if already_done:
            raise ConflictError(
                "Bài Đánh giá trình độ đầu vào chỉ làm 1 lần khi bắt đầu. Bạn có thể xem lại kết quả đã lưu hoặc học để thi lên cấp."
            )

        open_id = db.execute(
            text("""
                SELECT id FROM luot_lam
                WHERE nguoi_dung_id = :u AND loai_boc_cau = 'danh_gia_dau_vao' AND trang_thai = 'dang_lam'
                ORDER BY id DESC LIMIT 1
            """),
            {"u": uid},
        ).scalar_one_or_none()
        if open_id:
            db.commit()
            return int(open_id)

        if not _levels_by_order(db):
            raise RuleError("Chưa có cấp độ HSK nào được xuất bản")

        paper = _load_fixed_paper(db)
        res = db.execute(
            text("""
                INSERT INTO luot_lam (nguoi_dung_id, loai_boc_cau, trang_thai, vi_tri_hien_tai)
                VALUES (:u, 'danh_gia_dau_vao', 'dang_lam', 1)
            """),
            {"u": uid},
        )
        luot_id = int(res.lastrowid)

        for pos, item in enumerate(paper, start=1):
            qid = int(item["id"])
            fixed_seed = int(item.get("ma_goc_id") or qid)
            db.execute(
                text("""
                    INSERT INTO cau_tra_loi (luot_lam_id, cau_hoi_id, thu_tu, seed_xao, trang_thai_thao_tac)
                    VALUES (:l, :q, :t, :s, 'chua_thao_tac')
                """),
                {"l": luot_id, "q": qid, "t": pos, "s": fixed_seed},
            )

        db.commit()
        return luot_id
    except Exception:
        db.rollback()
        raise


def _lock_attempt(db: Session, luot_id: int, uid: int, for_update: bool = True) -> dict:
    lock = " FOR UPDATE" if for_update else ""
    row = db.execute(
        text(f"""
            SELECT id, nguoi_dung_id, trang_thai, vi_tri_hien_tai, bat_dau_luc, nop_luc
            FROM luot_lam
            WHERE id = :id AND loai_boc_cau = 'danh_gia_dau_vao'{lock}
        """),
        {"id": luot_id},
    ).mappings().first()
    if row is None or int(row["nguoi_dung_id"]) != uid:
        raise NotFoundError()
    return dict(row)


def _shape_current_step(db: Session, row: dict, total_steps: int) -> dict:
    questions, options = load_questions_by_ids(db, [int(row["cau_hoi_id"])])
    q = questions[int(row["cau_hoi_id"])]
    levels_by_id = _levels_by_id(db)
    actual_lv = levels_by_id.get(int(q["cap_do_id"]))
    actual_order = int(actual_lv["thu_tu"]) if actual_lv else 1
    listen_only = q["ky_nang"] == "nghe" and bool(q["tep_audio"])
    hide_pinyin = listen_only or actual_order >= 3
    thu_tu = int(row["thu_tu"])
    is_retest = thu_tu > TOTAL_QUESTIONS
    return {
        "thu_tu": thu_tu,
        "tong_so_cau": total_steps,
        "ky_nang": q["ky_nang"],
        "cap_hien_thi": actual_lv["ten"] if actual_lv else None,
        "la_retest": is_retest,
        "cap_retest_thu_tu": actual_order if is_retest else None,
        "cau_hoi": {
            "id": q["id"],
            "dang": q["dang"],
            "noi_dung": None if listen_only else student_stem(q),
            "cau_hoi_ngan": q.get("goi_y") if q["dang"] == "dien_chu" else None,
            "pinyin": None if hide_pinyin else q["pinyin"],
            "tep_hinh": q["tep_hinh"],
            "tep_audio": q["tep_audio"],
            "mo_ta_hinh": q["mo_ta_hinh"],
            "nghia_cau": q["dich_nghia"] if q["dang"] == "sap_xep" else None,
        },
        "phuong_an": shuffle_choice_options(q, options, row["seed_xao"]),
    }


def get_session(db: Session, luot_id: int, uid: int) -> dict:
    """Lấy trạng thái hiện tại của phiên đánh giá đầu vào (hỗ trợ cả 11 câu chính và các câu Retest nối thêm)."""
    attempt = _lock_attempt(db, luot_id, uid, for_update=False)
    total_rows = int(
        db.execute(text("SELECT COUNT(*) FROM cau_tra_loi WHERE luot_lam_id = :l"), {"l": luot_id}).scalar_one()
    )
    total_steps = max(TOTAL_QUESTIONS, total_rows)
    if attempt["trang_thai"] != "dang_lam":
        db.rollback()
        return {"id": luot_id, "trang_thai": attempt["trang_thai"], "tong_so_cau": total_steps, "hien_tai": None, "lich_su_buoc": []}

    done_rows = db.execute(
        text("""
            SELECT a.thu_tu, a.trang_thai_thao_tac
            FROM cau_tra_loi a
            WHERE a.luot_lam_id = :l AND a.trang_thai_thao_tac <> 'chua_thao_tac'
            ORDER BY a.thu_tu
        """),
        {"l": luot_id},
    ).mappings().all()
    lich_su_buoc = [
        {"thu_tu": int(r["thu_tu"]), "trang_thai_thao_tac": r["trang_thai_thao_tac"]}
        for r in done_rows
    ]

    cur_row = db.execute(
        text("""
            SELECT id, cau_hoi_id, thu_tu, seed_xao, trang_thai_thao_tac
            FROM cau_tra_loi
            WHERE luot_lam_id = :l AND trang_thai_thao_tac = 'chua_thao_tac'
            ORDER BY thu_tu LIMIT 1
        """),
        {"l": luot_id},
    ).mappings().first()
    if cur_row is None:
        db.rollback()
        return {"id": luot_id, "trang_thai": "san_sang_nop", "tong_so_cau": total_steps, "hien_tai": None, "lich_su_buoc": lich_su_buoc}

    step = _shape_current_step(db, dict(cur_row), total_steps)
    db.rollback()
    return {"id": luot_id, "trang_thai": "dang_lam", "tong_so_cau": total_steps, "hien_tai": step, "lich_su_buoc": lich_su_buoc}


def _attempt_outcomes(db: Session, luot_id: int) -> tuple[list[dict], set[int]]:
    rows = db.execute(
        text("""
            SELECT a.thu_tu, a.cau_hoi_id, a.trang_thai_thao_tac, q.ky_nang, q.dang, q.nguong_dat,
                   c.thu_tu AS cap_thu_tu, v.diem
            FROM cau_tra_loi a
            JOIN cau_hoi q ON q.id = a.cau_hoi_id
            JOIN cap_do c ON c.id = q.cap_do_id
            LEFT JOIN v_ket_qua_hien_hanh v ON v.cau_tra_loi_id = a.id
            WHERE a.luot_lam_id = :l
            ORDER BY a.thu_tu
        """),
        {"l": luot_id},
    ).mappings().all()
    outcomes: list[dict] = []
    used_qids: set[int] = set()
    for r in rows:
        used_qids.add(int(r["cau_hoi_id"]))
        pass_mark = float(r["nguong_dat"] or 6.0) if r["dang"] in ("viet_mo", "dich_cau") else 1.0
        outcomes.append({
            "thu_tu": int(r["thu_tu"]),
            "ky_nang": r["ky_nang"],
            "trang_thai_thao_tac": r["trang_thai_thao_tac"],
            "dung": r["diem"] is not None and float(r["diem"]) >= pass_mark,
            "cap_thuc_te_thu_tu": int(r["cap_thu_tu"] or 1),
        })
    return outcomes, used_qids


def _advance_or_finalize(db: Session, luot_id: int, cur_pos: int) -> tuple[bool, int | None]:
    """Chuyển sang câu kế tiếp; khi xong 11 câu (hoặc Retest) kiểm tra chốt chặn nền để nối 4 câu Retest hoặc chốt phiên."""
    next_open = db.execute(
        text("""
            SELECT thu_tu FROM cau_tra_loi
            WHERE luot_lam_id = :l AND trang_thai_thao_tac = 'chua_thao_tac'
            ORDER BY thu_tu LIMIT 1
        """),
        {"l": luot_id},
    ).scalar_one_or_none()
    if next_open is not None:
        db.execute(text("UPDATE luot_lam SET vi_tri_hien_tai = :v WHERE id = :id"), {"v": int(next_open), "id": luot_id})
        return False, None

    total_rows = int(db.execute(text("SELECT COUNT(*) FROM cau_tra_loi WHERE luot_lam_id = :l"), {"l": luot_id}).scalar_one())
    if cur_pos < TOTAL_QUESTIONS and total_rows < TOTAL_QUESTIONS:
        next_pos = cur_pos + 1
        paper = _load_fixed_paper(db)
        used = {
            int(r[0])
            for r in db.execute(text("SELECT cau_hoi_id FROM cau_tra_loi WHERE luot_lam_id = :l"), {"l": luot_id}).all()
        }
        preferred = paper[next_pos - 1]
        item = preferred if int(preferred["id"]) not in used else next((x for x in paper if int(x["id"]) not in used), None)
        if item is None:
            raise RuleError("Đề khảo sát đầu vào cố định không đủ câu hỏi không trùng lặp.")
        qid = int(item["id"])
        db.execute(
            text("""
                INSERT INTO cau_tra_loi (luot_lam_id, cau_hoi_id, thu_tu, seed_xao, trang_thai_thao_tac)
                VALUES (:l, :q, :t, :s, 'chua_thao_tac')
            """),
            {"l": luot_id, "q": qid, "t": next_pos, "s": int(item.get("ma_goc_id") or qid)},
        )
        db.execute(text("UPDATE luot_lam SET vi_tri_hien_tai = :v WHERE id = :id"), {"v": next_pos, "id": luot_id})
        return False, None

    outcomes, used_qids = _attempt_outcomes(db, luot_id)
    eval_res = evaluate_placement_level(outcomes)
    retest_lv = eval_res.get("can_retest_cap")
    if retest_lv is not None:
        try:
            retest_items = _load_retest_paper(db, int(retest_lv), used_qids)
        except (RuleError, ValueError):
            retest_items = []
        if retest_items:
            max_pos = int(
                db.execute(text("SELECT COALESCE(MAX(thu_tu), 0) FROM cau_tra_loi WHERE luot_lam_id = :l"), {"l": luot_id}).scalar_one()
            )
            for offset, item in enumerate(retest_items, start=1):
                qid = int(item["id"])
                db.execute(
                    text("""
                        INSERT INTO cau_tra_loi (luot_lam_id, cau_hoi_id, thu_tu, seed_xao, trang_thai_thao_tac)
                        VALUES (:l, :q, :t, :s, 'chua_thao_tac')
                    """),
                    {
                        "l": luot_id,
                        "q": qid,
                        "t": max_pos + offset,
                        "s": int(item.get("ma_goc_id") or qid),
                    },
                )
            db.execute(
                text("UPDATE luot_lam SET vi_tri_hien_tai = :v WHERE id = :id"),
                {"v": max_pos + 1, "id": luot_id},
            )
            return False, int(retest_lv)

    db.execute(
        text("""
            UPDATE luot_lam
            SET trang_thai = 'da_nop', nop_luc = NOW(), ly_do_nop = 'nop_tay', vi_tri_hien_tai = :v
            WHERE id = :id
        """),
        {"v": total_rows, "id": luot_id},
    )
    db.execute(
        text("""
            INSERT IGNORE INTO ket_qua_xep_cap_dau_vao (luot_lam_id, trang_thai_phan_tich)
            VALUES (:l, 'chua')
        """),
        {"l": luot_id},
    )
    return True, None


def submit_step(db: Session, luot_id: int, uid: int, body) -> dict:
    """Lưu câu trả lời hoặc Bỏ qua của vị trí hiện tại, chấm ngay bằng code và sang câu kế tiếp (hoặc bật Retest)."""
    try:
        attempt = _lock_attempt(db, luot_id, uid, for_update=True)
        if attempt["trang_thai"] != "dang_lam":
            raise ConflictError("Phiên đánh giá này đã nộp xong")

        cur = db.execute(
            text("""
                SELECT id, cau_hoi_id, thu_tu, seed_xao, phien_ban_luu
                FROM cau_tra_loi
                WHERE luot_lam_id = :l AND trang_thai_thao_tac = 'chua_thao_tac'
                ORDER BY thu_tu LIMIT 1 FOR UPDATE
            """),
            {"l": luot_id},
        ).mappings().first()
        if cur is None:
            raise ConflictError("Không còn câu hỏi chờ trả lời")
        if int(cur["cau_hoi_id"]) != body.cau_hoi_id:
            raise ConflictError("Câu hỏi gửi lên không khớp vị trí hiện tại")

        questions, options = load_questions_by_ids(db, [body.cau_hoi_id])
        q = questions[body.cau_hoi_id]
        option_id, van_ban = None, None
        if not body.bo_qua:
            if q["dang"] in CHOICE_TYPES:
                if body.phuong_an_chon_id is not None:
                    allowed = {o["id"] for o in shuffle_choice_options(q, options, None)}
                    if body.phuong_an_chon_id not in allowed:
                        raise RuleError("Phương án chọn không thuộc câu hỏi này")
                    option_id = body.phuong_an_chon_id
            else:
                van_ban = (body.van_ban or "").strip() or None

        is_skipped = bool(body.bo_qua)
        if not is_skipped and option_id is None and van_ban is None:
            raise RuleError("Vui lòng nhập câu trả lời trước khi tiếp tục; nếu chưa biết hãy bấm Chưa biết.")
        trang_thai_tt = "bo_qua" if is_skipped else "da_tra_loi"
        new_pbl = int(cur["phien_ban_luu"]) + 1
        elapsed = min(max(int(body.thoi_gian_lam_giay or 0), 0), 3600) if body.thoi_gian_lam_giay is not None else None
        answer_id = int(cur["id"])
        cur_pos = int(cur["thu_tu"])

        db.execute(
            text("""
                UPDATE cau_tra_loi
                SET phuong_an_chon_id = :o,
                    van_ban = :v,
                    trang_thai_thao_tac = :tt,
                    thoi_gian_lam_giay = :tg,
                    xac_nhan_luc = NOW(),
                    phien_ban_luu = :pbl
                WHERE id = :id
            """),
            {
                "o": None if is_skipped else option_id,
                "v": None if is_skipped else van_ban,
                "tt": trang_thai_tt,
                "tg": elapsed,
                "pbl": new_pbl,
                "id": answer_id,
            },
        )

        if q["dang"] in OBJECTIVE_TYPES:
            ans_dict = {"phuong_an_chon_id": option_id, "van_ban": van_ban}
            right = (not is_skipped) and bool(is_correct(q, ans_dict, options))
            if not right and not is_skipped and q["dang"] == "dien_chu":
                bien_the = [
                    str(o.get("noi_dung") or "")
                    for o in options.get(int(q["id"]), {}).get("chap_nhan", [])
                ]
                right = matches_variants(van_ban, bien_the)
            db.execute(
                text("""
                    INSERT INTO ket_qua_cham_cau_tra_loi (cau_tra_loi_id, lan, nguon, trang_thai, phien_ban_luu, diem)
                    VALUES (:a, 1, 'code', 'hoan_tat', :pbl, :d)
                """),
                {"a": answer_id, "pbl": new_pbl, "d": 1 if right else 0},
            )
        elif is_skipped:
            db.execute(
                text("""
                    INSERT INTO ket_qua_cham_cau_tra_loi (cau_tra_loi_id, lan, nguon, trang_thai, phien_ban_luu, diem, nhan_xet)
                    VALUES (:a, 1, 'code', 'hoan_tat', :pbl, 0, 'Bạn đã bỏ qua câu này.')
                """),
                {"a": answer_id, "pbl": new_pbl},
            )

        finished, retest_lv = _advance_or_finalize(db, luot_id, cur_pos)
        db.commit()
    except Exception:
        db.rollback()
        raise

    if finished:
        return {
            "da_nop": True,
            "luot_id": luot_id,
            "hien_tai": None,
            "bat_retest": False,
            "cap_retest": None,
        }
    return {
        **get_session(db, luot_id, uid),
        "da_nop": False,
        "bat_retest": retest_lv is not None,
        "cap_retest": retest_lv,
    }


def _audio_file_missing(tep_audio: str) -> bool:
    """Tệp âm thanh không có trên máy chủ hoặc rỗng (0 byte) -> lỗi kỹ thuật thật."""
    rel = tep_audio.removeprefix("/media/").lstrip("/")
    f = UPLOADS_DIR / rel
    return not f.is_file() or f.stat().st_size == 0


def report_broken_audio(db: Session, luot_id: int, uid: int, cau_hoi_id: int) -> dict:
    """Học viên báo lỗi âm thanh cho câu đang mở: ghi `loi_ky_thuat` rồi sang câu kế tiếp."""
    try:
        attempt = _lock_attempt(db, luot_id, uid, for_update=True)
        if attempt["trang_thai"] != "dang_lam":
            raise ConflictError("Phiên đánh giá đã kết thúc")

        cur = db.execute(
            text("""
                SELECT a.id, a.cau_hoi_id, a.thu_tu, q.tep_audio
                FROM cau_tra_loi a JOIN cau_hoi q ON q.id = a.cau_hoi_id
                WHERE a.luot_lam_id = :l AND a.trang_thai_thao_tac = 'chua_thao_tac'
                ORDER BY a.thu_tu LIMIT 1 FOR UPDATE
            """),
            {"l": luot_id},
        ).mappings().first()
        if cur is None:
            raise ConflictError("Không có câu đang mở")
        if int(cur["cau_hoi_id"]) != cau_hoi_id:
            raise ConflictError("Câu hỏi gửi lên không khớp vị trí hiện tại")
        if not cur["tep_audio"]:
            raise RuleError("Câu này không có âm thanh")
        if not _audio_file_missing(cur["tep_audio"]):
            raise RuleError(
                "Âm thanh của câu này vẫn phát bình thường. Hãy tải lại trang và nghe lại, hoặc bấm Chưa biết nếu chưa nghe được."
            )

        db.execute(
            text("""
                UPDATE cau_tra_loi
                SET phuong_an_chon_id = NULL, van_ban = NULL,
                    trang_thai_thao_tac = 'loi_ky_thuat', xac_nhan_luc = NOW()
                WHERE id = :id
            """),
            {"id": cur["id"]},
        )
        db.execute(
            text("INSERT INTO bao_loi_va_phuc_khao (cau_tra_loi_id, loai, ly_do) VALUES (:a, 'noi_dung', :r)"),
            {
                "a": cur["id"],
                "r": "[Âm thanh lỗi hoặc không khớp] Học viên báo không phát được âm thanh trong Đánh giá đầu vào; máy chủ không tìm thấy tệp hoặc tệp rỗng.",
            },
        )
        finished, retest_lv = _advance_or_finalize(db, luot_id, int(cur["thu_tu"]))
        db.commit()
    except Exception:
        db.rollback()
        raise

    if finished:
        return {"da_nop": True, "luot_id": luot_id, "hien_tai": None, "bat_retest": False, "cap_retest": None}
    return {**get_session(db, luot_id, uid), "da_nop": False, "bat_retest": retest_lv is not None, "cap_retest": retest_lv}


def placement_question_context(db: Session, luot_id: int, uid: int, cau_hoi_id: int) -> str:
    """Ngữ cảnh Hỏi Xiang cho một câu trong bài Khảo sát đầu vào (chỉ mở sau khi nộp bài)."""
    attempt = _lock_attempt(db, luot_id, uid, for_update=False)
    if attempt["trang_thai"] != "da_nop":
        raise ConflictError("Hỏi Xiang mở sau khi hoàn thành bài khảo sát")
    row = db.execute(
        text("""
            SELECT a.thu_tu, a.seed_xao, a.trang_thai_thao_tac, a.phuong_an_chon_id, a.van_ban,
                   v.diem, c.ten AS ten_cap
            FROM cau_tra_loi a
            JOIN cau_hoi q ON q.id = a.cau_hoi_id
            LEFT JOIN cap_do c ON c.id = q.cap_do_id
            LEFT JOIN v_ket_qua_hien_hanh v ON v.cau_tra_loi_id = a.id
            WHERE a.luot_lam_id = :l AND a.cau_hoi_id = :q
        """),
        {"l": luot_id, "q": cau_hoi_id},
    ).mappings().first()
    if row is None:
        raise RuleError("Câu hỏi không thuộc phiên khảo sát này")

    questions, options = load_questions_by_ids(db, [cau_hoi_id])
    q = questions[cau_hoi_id]
    skill_vi = {"nghe": "Nghe hiểu", "doc": "Đọc hiểu", "tu_vung": "Từ vựng", "viet": "Viết / Ngữ pháp"}
    lines = [
        f"Đánh giá trình độ đầu vào · Câu {row['thu_tu']} ({row['ten_cap'] or 'HSK'}, {skill_vi.get(q['ky_nang'], q['ky_nang'])})"
    ]
    if q.get("goi_y"):
        lines.append(f"Yêu cầu câu hỏi: {q['goi_y']}")
    if q.get("noi_dung"):
        lines.append(f"Đề: {q['noi_dung']}")
    if q.get("pinyin"):
        lines.append(f"Pinyin: {q['pinyin']}")
    if q.get("loi_nghe"):
        lines.append(f"Lời nghe: {q['loi_nghe']}")
    if q["dang"] in CHOICE_TYPES:
        shown = displayed_choice_labels(q, options, row.get("seed_xao"), numbered=True)
        label = {o["id"]: f"{lab}. {o['noi_dung'] or '(hình)'}" for lab, o in shown}
        lines.append(f"Học viên chọn: {label.get(row['phuong_an_chon_id'], 'bỏ qua')}")
        lines.append(f"Đáp án đúng: {label.get(correct_option_id(q, options), 'không rõ')}")
    else:
        ans_txt = "Bỏ qua (Chưa biết)" if row["trang_thai_thao_tac"] == "bo_qua" else (row["van_ban"] or "bỏ trống")
        lines.append(f"Học viên trả lời: {ans_txt}")
        accepted = [o["noi_dung"] for o in options[q["id"]]["chap_nhan"] if o.get("noi_dung")]
        if accepted:
            lines.append("Đáp án chấp nhận: " + " / ".join(accepted))
    pass_mark = float(q["nguong_dat"] or 6.0) if q["dang"] in ("viet_mo", "dich_cau") else 1.0
    is_right = row["diem"] is not None and float(row["diem"]) >= pass_mark
    lines.append(f"Kết quả: {'Đúng' if is_right else 'Chưa đúng'}")
    for key, name in (("dich_nghia", "Nghĩa chuẩn"), ("giai_thich", "Giải thích")):
        if q.get(key):
            lines.append(f"{name}: {q[key]}")
    return "\n".join(lines)


def defer_placement(db: Session, uid: int) -> None:
    """Giữ tương thích endpoint cũ: chuyển sang gọi skip_placement khi người dùng muốn bắt đầu từ 0."""
    raise ConflictError(
        "Hãy hoàn thành bài khảo sát hoặc bấm 'Bỏ qua khảo sát — Bắt đầu từ con số 0' để vào lộ trình HSK 1."
    )


def save_target_level(db: Session, uid: int, cap_do_id: int | None) -> dict:
    """Lưu cấp HSK mục tiêu tùy chọn của học viên vào `nguoi_dung.ks_cap_muc_tieu_id`."""
    try:
        if cap_do_id is not None:
            ok = db.execute(
                text("SELECT 1 FROM cap_do WHERE id = :id AND trang_thai = 'da_dang'"),
                {"id": cap_do_id},
            ).first()
            if not ok:
                raise RuleError("Cấp độ mục tiêu không hợp lệ")
        db.execute(
            text("""
                UPDATE nguoi_dung
                SET ks_cap_muc_tieu_id = :cap,
                    ks_trang_thai = 'da_tra_loi'
                WHERE id = :u
            """),
            {"cap": cap_do_id, "u": uid},
        )
        db.commit()
        return {"cap_muc_tieu_id": cap_do_id}
    except Exception:
        db.rollback()
        raise
