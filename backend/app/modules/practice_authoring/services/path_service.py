"""Lộ trình Ôn luyện do Giảng viên soạn: chủ đề (noi_dung_luyen_thi.loai='chu_de') theo cấp + kỹ năng,
mỗi chủ đề có bài 1–4 (loai='bai') và kiểm tra cuối chủ đề (loai='cuoi_chu_de', vị trí 5).

- Bài trỏ chu_de_id tới dòng gốc của chủ đề (ổn định qua các phiên bản chủ đề).
- Phiên bản: nháp sửa trực tiếp; bản đã đăng muốn sửa thì tạo bản nháp mới; đăng bản mới thì bản đang dùng cũ chuyển đã ẩn.
- Thứ tự chủ đề (vi_tri) chỉ là sắp xếp hiển thị nên đổi trực tiếp, không tạo phiên bản.
"""
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.database.root_id import next_root_id
from app.modules.common.service_errors import ConflictError, NotFoundError, RuleError
from app.modules.common.sql_helpers import delete_draft_root_row
from app.modules.exam_authoring.repositories.exam_rows import (
    delete_exam_row,
    has_attempts,
    list_items,
    replace_items,
    set_exam_status,
)
from app.modules.questions.repositories.question_rows import find_question, list_options
from app.modules.questions.services.get_question import _shape

LESSON_MIN = {"bai": 5, "cuoi_chu_de": 10}
_FIELDS = "id, ma_goc_id, phien_ban, loai, loai_chu_de, chu_de_id, cap_do_id, ky_nang, ten, muc_tieu, vi_tri, tai_lieu_id, trang_thai, tao_luc"


def _lesson_min(kind: str, land: dict) -> int:
    return 1 if kind == "bai" and land["loai_chu_de"] == "bo_tro" else LESSON_MIN[kind]


def find_set(db: Session, bo_de_id: int, kinds: tuple[str, ...], for_update: bool = False) -> dict:
    lock = " FOR UPDATE" if for_update else ""
    marks = ", ".join(f"'{k}'" for k in kinds)
    row = db.execute(text(f"SELECT {_FIELDS} FROM noi_dung_luyen_thi WHERE id = :id AND loai IN ({marks}){lock}"), {"id": bo_de_id}).mappings().first()
    if row is None:
        raise NotFoundError()
    return dict(row)


def _latest(db: Session, ma_goc_id: int) -> int:
    return int(db.execute(text("SELECT MAX(phien_ban) FROM noi_dung_luyen_thi WHERE ma_goc_id = :g"), {"g": ma_goc_id}).scalar_one())


def _insert(db: Session, v: dict, ma_goc_id: int | None, phien_ban: int, uid: int) -> int:
    params = {k: v.get(k) for k in ("loai", "chu_de_id", "cap_do_id", "ky_nang", "ten", "muc_tieu", "vi_tri", "tai_lieu_id")}
    params.update({"phien_ban": phien_ban, "uid": uid, "loai_chu_de": v.get("loai_chu_de", "chinh")})
    if ma_goc_id is None:
        new_id = next_root_id(db, "noi_dung_luyen_thi")
        params.update({"id": new_id, "ma_goc_id": new_id})
        cols, vals = "id, ", ":id, "
    else:
        params["ma_goc_id"] = ma_goc_id
        cols, vals = "", ""
    result = db.execute(
        text(f"""
            INSERT INTO noi_dung_luyen_thi ({cols}ma_goc_id, phien_ban, loai, loai_chu_de, chu_de_id, cap_do_id, ky_nang, ten, muc_tieu,
                               vi_tri, tai_lieu_id, trang_thai, nguoi_tao_id)
            VALUES ({vals}:ma_goc_id, :phien_ban, :loai, :loai_chu_de, :chu_de_id, :cap_do_id, :ky_nang, :ten, :muc_tieu,
                    :vi_tri, :tai_lieu_id, 'nhap', :uid)
        """),
        params,
    )
    return params.get("id") or int(result.lastrowid)


def _publish(db: Session, row: dict) -> None:
    db.execute(text("UPDATE noi_dung_luyen_thi SET trang_thai = 'da_an' WHERE ma_goc_id = :g AND trang_thai = 'da_dang'"), {"g": row["ma_goc_id"]})
    set_exam_status(db, row["id"], "da_dang")


def _status_change(db: Session, row: dict, action: str) -> None:
    if action == "an":
        if row["trang_thai"] != "da_dang":
            raise ConflictError("Chỉ ẩn được mục đang đăng")
        set_exam_status(db, row["id"], "da_an")
    elif action == "hien":
        if row["trang_thai"] != "da_an":
            raise ConflictError("Chỉ hiện lại được mục đã ẩn")
        if row["phien_ban"] != _latest(db, row["ma_goc_id"]):
            raise ConflictError("Chỉ hiện lại được phiên bản mới nhất")
        set_exam_status(db, row["id"], "da_dang")


# ---------------- Bản đồ lộ trình ----------------

def get_path(db: Session, cap_do_id: int, ky_nang: str) -> dict:
    lands = db.execute(
        text("""
            SELECT b.id, b.ma_goc_id, b.phien_ban, b.ten, b.muc_tieu, b.vi_tri, b.trang_thai, b.loai_chu_de,
                   EXISTS(SELECT 1 FROM noi_dung_luyen_thi p WHERE p.ma_goc_id = b.ma_goc_id AND p.trang_thai = 'da_dang') AS co_ban_dang_dung
            FROM noi_dung_luyen_thi b
            WHERE b.loai = 'chu_de' AND b.cap_do_id = :cap AND b.ky_nang = :ky
              AND b.phien_ban = (SELECT MAX(x.phien_ban) FROM noi_dung_luyen_thi x WHERE x.ma_goc_id = b.ma_goc_id)
            ORDER BY b.vi_tri IS NULL, b.vi_tri, b.id
        """),
        {"cap": cap_do_id, "ky": ky_nang},
    ).mappings().all()
    result = []
    for land in lands:
        lessons = db.execute(
            text("""
                SELECT b.id, b.ma_goc_id, b.phien_ban, b.loai, b.vi_tri, b.ten, b.trang_thai,
                       (SELECT COUNT(*) FROM noi_dung_luyen_thi_cau_hoi i WHERE i.bo_de_id = b.id AND i.la_cau_vi_du = 0) AS so_cau,
                       EXISTS(SELECT 1 FROM noi_dung_luyen_thi p WHERE p.ma_goc_id = b.ma_goc_id AND p.trang_thai = 'da_dang') AS co_ban_dang_dung
                FROM noi_dung_luyen_thi b
                WHERE b.chu_de_id = :chu_de AND b.loai IN ('bai', 'cuoi_chu_de')
                  AND b.phien_ban = (SELECT MAX(x.phien_ban) FROM noi_dung_luyen_thi x WHERE x.ma_goc_id = b.ma_goc_id)
                ORDER BY b.vi_tri
            """),
            {"chu_de": land["ma_goc_id"]},
        ).mappings().all()
        result.append({
            **dict(land),
            "co_ban_dang_dung": bool(land["co_ban_dang_dung"]),
            "bai": [{**dict(x), "co_ban_dang_dung": bool(x["co_ban_dang_dung"]), "can_toi_thieu": _lesson_min(x["loai"], land)} for x in lessons],
        })
    return {"cap_do_id": cap_do_id, "ky_nang": ky_nang, "chu_de": result}


# ---------------- Chủ đề ----------------

def create_land(db: Session, body, uid: int) -> int:
    try:
        level = db.execute(text("SELECT thu_tu FROM cap_do WHERE id = :id"), {"id": body.cap_do_id}).scalar_one_or_none()
        if level is None:
            raise RuleError("Cấp độ không tồn tại")
        if level == 1 and body.ky_nang == "viet":
            raise RuleError("Chỉ tạo chủ đề Viết từ HSK 2 trở lên.")
        next_pos = db.execute(
            text("""SELECT COALESCE(MAX(vi_tri), 0) + 1 FROM noi_dung_luyen_thi
                    WHERE loai = 'chu_de' AND cap_do_id = :cap AND ky_nang = :ky FOR UPDATE"""),
            {"cap": body.cap_do_id, "ky": body.ky_nang},
        ).scalar_one()
        new_id = _insert(db, {"loai": "chu_de", "loai_chu_de": body.loai_chu_de, "cap_do_id": body.cap_do_id, "ky_nang": body.ky_nang,
                              "ten": body.ten, "muc_tieu": body.muc_tieu, "vi_tri": int(next_pos)}, None, 1, uid)
        db.commit()
        return new_id
    except Exception:
        db.rollback()
        raise


def update_land(db: Session, bo_de_id: int, body, uid: int) -> int:
    try:
        row = find_set(db, bo_de_id, ("chu_de",), for_update=True)
        if row["phien_ban"] != _latest(db, row["ma_goc_id"]):
            raise ConflictError("Đây không phải phiên bản mới nhất")
        if row["trang_thai"] == "nhap":
            db.execute(text("UPDATE noi_dung_luyen_thi SET ten = :ten, muc_tieu = :mt WHERE id = :id"),
                       {"ten": body.ten, "mt": body.muc_tieu, "id": row["id"]})
            result = row["id"]
        else:
            result = _insert(db, {**row, "ten": body.ten, "muc_tieu": body.muc_tieu}, row["ma_goc_id"], row["phien_ban"] + 1, uid)
        db.commit()
        return result
    except Exception:
        db.rollback()
        raise


def move_land(db: Session, bo_de_id: int, direction: str) -> None:
    """Đổi chỗ với chủ đề liền kề (cùng cấp, kỹ năng); đổi vi_tri trên mọi phiên bản của hai chủ đề."""
    try:
        row = find_set(db, bo_de_id, ("chu_de",), for_update=True)
        op, order = ("<", "DESC") if direction == "len" else (">", "ASC")
        neighbour = db.execute(
            text(f"""
                SELECT b.ma_goc_id, b.vi_tri FROM noi_dung_luyen_thi b
                WHERE b.loai = 'chu_de' AND b.cap_do_id = :cap AND b.ky_nang = :ky AND b.ma_goc_id <> :g
                  AND b.vi_tri {op} :pos
                  AND b.phien_ban = (SELECT MAX(x.phien_ban) FROM noi_dung_luyen_thi x WHERE x.ma_goc_id = b.ma_goc_id)
                ORDER BY b.vi_tri {order} LIMIT 1 FOR UPDATE
            """),
            {"cap": row["cap_do_id"], "ky": row["ky_nang"], "g": row["ma_goc_id"], "pos": row["vi_tri"] or 0},
        ).mappings().first()
        if neighbour is None:
            raise ConflictError("Chủ đề đã ở đầu/cuối danh sách")
        db.execute(text("UPDATE noi_dung_luyen_thi SET vi_tri = :p WHERE ma_goc_id = :g"), {"p": neighbour["vi_tri"], "g": row["ma_goc_id"]})
        db.execute(text("UPDATE noi_dung_luyen_thi SET vi_tri = :p WHERE ma_goc_id = :g"), {"p": row["vi_tri"], "g": neighbour["ma_goc_id"]})
        db.commit()
    except Exception:
        db.rollback()
        raise


def land_status(db: Session, bo_de_id: int, action: str) -> None:
    try:
        row = find_set(db, bo_de_id, ("chu_de",), for_update=True)
        if action == "dang":
            if row["trang_thai"] != "nhap":
                raise ConflictError("Chỉ đăng được bản nháp")
            _publish(db, row)
        else:
            _status_change(db, row, action)
        db.commit()
    except Exception:
        db.rollback()
        raise


def delete_land(db: Session, bo_de_id: int) -> None:
    try:
        row = find_set(db, bo_de_id, ("chu_de",), for_update=True)
        if row["trang_thai"] != "nhap":
            raise ConflictError("Chỉ xóa được chủ đề nháp; chủ đề đã đăng thì dùng Ẩn")
        if row["ma_goc_id"] == row["id"]:
            if db.execute(text("SELECT EXISTS(SELECT 1 FROM noi_dung_luyen_thi WHERE chu_de_id = :g)"), {"g": row["ma_goc_id"]}).scalar_one():
                raise ConflictError("Chủ đề còn bài, xóa các bài trước")
            if db.execute(text("SELECT EXISTS(SELECT 1 FROM luot_lam WHERE chu_de_dich_id = :g)"), {"g": row["ma_goc_id"]}).scalar_one():
                raise ConflictError("Chủ đề đã có lượt làm, không xóa được")
            if db.execute(text("SELECT COUNT(*) FROM noi_dung_luyen_thi WHERE ma_goc_id = :g"), {"g": row["ma_goc_id"]}).scalar_one() > 1:
                raise ConflictError("Không xóa được phiên bản gốc khi đã có phiên bản sau")
            used = db.execute(text("""
                SELECT EXISTS(SELECT 1 FROM luot_lam WHERE bo_de_id = :id)
                    OR EXISTS(SELECT 1 FROM nhat_ky_nang_luong_kinh_nghiem WHERE bo_de_goc_id = :id)
                    OR EXISTS(SELECT 1 FROM goi_y_lo_trinh WHERE bo_de_id = :id)
            """), {"id": row["id"]}).scalar_one()
            if used:
                raise ConflictError("Chủ đề còn dữ liệu liên quan, không xóa được")
        delete_draft_root_row(db, row, lambda: delete_exam_row(db, row["id"]))
        db.commit()
    except Exception:
        db.rollback()
        raise


# ---------------- Bài và kiểm tra cuối chủ đề ----------------

def _check_material(db: Session, tai_lieu_id: int | None) -> None:
    if tai_lieu_id and not db.execute(text("SELECT EXISTS(SELECT 1 FROM tai_lieu WHERE id = :id)"), {"id": tai_lieu_id}).scalar_one():
        raise RuleError("Tài liệu không tồn tại")


def _slot_taken(db: Session, chu_de_goc: int, vi_tri: int, except_goc: int | None = None) -> bool:
    return bool(db.execute(
        text("""SELECT 1 FROM noi_dung_luyen_thi WHERE chu_de_id = :t AND vi_tri = :v AND ma_goc_id <> COALESCE(:g, 0)
                AND loai IN ('bai', 'cuoi_chu_de') LIMIT 1"""),
        {"t": chu_de_goc, "v": vi_tri, "g": except_goc},
    ).first())


def create_lesson(db: Session, body, uid: int) -> int:
    try:
        land = find_set(db, body.chu_de_id, ("chu_de",), for_update=True)
        chu_de_goc = land["ma_goc_id"]
        loai = "cuoi_chu_de" if body.vi_tri == 5 else "bai"
        if _slot_taken(db, chu_de_goc, body.vi_tri):
            raise ConflictError("Vị trí này trong chủ đề đã có bài")
        _check_material(db, body.tai_lieu_id)
        new_id = _insert(db, {"loai": loai, "chu_de_id": chu_de_goc, "ten": body.ten, "muc_tieu": body.muc_tieu,
                              "vi_tri": body.vi_tri, "tai_lieu_id": body.tai_lieu_id}, None, 1, uid)
        db.commit()
        return new_id
    except Exception:
        db.rollback()
        raise


def _load_draft_lesson(db: Session, bo_de_id: int) -> dict:
    row = find_set(db, bo_de_id, ("bai", "cuoi_chu_de"), for_update=True)
    if row["trang_thai"] != "nhap":
        raise ConflictError("Bài đã đăng. Bấm “Tạo bản nháp để sửa” trước khi chỉnh.")
    return row


def update_lesson(db: Session, bo_de_id: int, body) -> None:
    try:
        row = _load_draft_lesson(db, bo_de_id)
        _check_material(db, body.tai_lieu_id)
        db.execute(text("UPDATE noi_dung_luyen_thi SET ten = :ten, muc_tieu = :mt, tai_lieu_id = :tl WHERE id = :id"),
                   {"ten": body.ten, "mt": body.muc_tieu, "tl": body.tai_lieu_id, "id": row["id"]})
        db.commit()
    except Exception:
        db.rollback()
        raise


def _land_of(db: Session, lesson: dict) -> dict:
    land = db.execute(
        text(f"SELECT {_FIELDS} FROM noi_dung_luyen_thi WHERE ma_goc_id = :g ORDER BY phien_ban DESC LIMIT 1"),
        {"g": lesson["chu_de_id"]},
    ).mappings().first()
    return dict(land)


def _scope(db: Session, cau_hoi_id: int) -> tuple[dict, dict]:
    row = find_question(db, cau_hoi_id)
    if row is None:
        raise RuleError(f"Câu hỏi #{cau_hoi_id} không tồn tại")
    if row["dang"] == "ngu_lieu":
        raise RuleError(f"Câu #{cau_hoi_id} là ngữ liệu: hãy thêm các câu con của nó")
    owner = find_question(db, row["cau_cha_id"]) if row["cau_cha_id"] else row
    return row, owner


def _check_final_format(lesson: dict, land: dict, question: dict) -> None:
    if lesson["loai"] == "cuoi_chu_de" and (
        question["dang"] == "dich_cau" or (question["dang"] == "viet_mo" and land["ky_nang"] != "viet")
    ):
        raise RuleError("Kiểm tra cuối chủ đề chỉ dùng Viết mở trong chủ đề Viết và không dùng Dịch câu")


def set_lesson_items(db: Session, bo_de_id: int, items) -> None:
    try:
        lesson = _load_draft_lesson(db, bo_de_id)
        land = _land_of(db, lesson)
        seen, prepared = set(), []
        for item in items:
            if item.cau_hoi_id in seen:
                raise RuleError(f"Câu #{item.cau_hoi_id} bị thêm 2 lần")
            seen.add(item.cau_hoi_id)
            row, owner = _scope(db, item.cau_hoi_id)
            if owner["cap_do_id"] != land["cap_do_id"] or owner["ky_nang"] != land["ky_nang"]:
                raise RuleError(f"Câu #{item.cau_hoi_id} không cùng cấp và kỹ năng với chủ đề")
            _check_final_format(lesson, land, row)
            prepared.append({"cau_hoi_id": item.cau_hoi_id, "phan": None, "la_cau_vi_du": False})
        replace_items(db, bo_de_id, prepared)
        db.commit()
    except Exception:
        db.rollback()
        raise


def lesson_draft(db: Session, bo_de_id: int, uid: int) -> int:
    try:
        row = find_set(db, bo_de_id, ("bai", "cuoi_chu_de"), for_update=True)
        if row["trang_thai"] == "nhap":
            return row["id"]
        if row["phien_ban"] != _latest(db, row["ma_goc_id"]):
            raise ConflictError("Đã có phiên bản mới hơn của bài này")
        new_id = _insert(db, row, row["ma_goc_id"], row["phien_ban"] + 1, uid)
        replace_items(db, new_id, list_items(db, row["id"]))
        db.commit()
        return new_id
    except Exception:
        db.rollback()
        raise


def lesson_status(db: Session, bo_de_id: int, action: str) -> None:
    try:
        row = find_set(db, bo_de_id, ("bai", "cuoi_chu_de"), for_update=True)
        if action == "dang":
            if row["trang_thai"] != "nhap":
                raise ConflictError("Chỉ đăng được bản nháp")
            land = _land_of(db, row)
            items = list_items(db, row["id"])
            need = _lesson_min(row["loai"], land)
            if len(items) < need:
                raise RuleError(f"{'Kiểm tra cuối chủ đề' if row['loai'] == 'cuoi_chu_de' else 'Bài'} cần ít nhất {need} câu")
            for item in items:
                q, owner = _scope(db, item["cau_hoi_id"])
                if q["trang_thai"] != "da_dang" or owner["trang_thai"] != "da_dang":
                    raise RuleError(f"Câu #{owner['ma_goc_id']} chưa đăng hoặc đã ẩn")
                if not owner["dung_on_luyen"]:
                    raise RuleError(f"Câu #{owner['ma_goc_id']} chưa bật “Dùng cho Ôn luyện”")
                if owner["cap_do_id"] != land["cap_do_id"] or owner["ky_nang"] != land["ky_nang"]:
                    raise RuleError(f"Câu #{owner['ma_goc_id']} không cùng cấp và kỹ năng với chủ đề")
                _check_final_format(row, land, q)
            if row["tai_lieu_id"]:
                ok = db.execute(
                    text("""SELECT EXISTS(SELECT 1 FROM tai_lieu t JOIN tai_lieu v ON v.ma_goc_id = t.ma_goc_id
                            WHERE t.id = :id AND v.trang_thai = 'da_dang')"""),
                    {"id": row["tai_lieu_id"]},
                ).scalar_one()
                if not ok:
                    raise RuleError("Tài liệu gắn với bài chưa được đăng")
            _publish(db, row)
        else:
            _status_change(db, row, action)
        db.commit()
    except Exception:
        db.rollback()
        raise


def delete_lesson(db: Session, bo_de_id: int) -> None:
    try:
        row = _load_draft_lesson(db, bo_de_id)
        if has_attempts(db, row["id"]):
            raise ConflictError("Bài đã có người làm, không xóa được")
        if row["phien_ban"] == 1 and db.execute(text("SELECT COUNT(*) FROM noi_dung_luyen_thi WHERE ma_goc_id = :g"), {"g": row["ma_goc_id"]}).scalar_one() > 1:
            raise ConflictError("Không xóa được phiên bản gốc khi đã có phiên bản sau")
        delete_draft_root_row(db, row, lambda: delete_exam_row(db, row["id"]))
        db.commit()
    except Exception:
        db.rollback()
        raise


def get_lesson_detail(db: Session, bo_de_id: int) -> dict:
    row = find_set(db, bo_de_id, ("bai", "cuoi_chu_de"))
    land = _land_of(db, row)
    row["chu_de"] = {k: land[k] for k in ("id", "ma_goc_id", "ten", "cap_do_id", "ky_nang", "trang_thai")}
    row["phien_ban_moi_nhat"] = _latest(db, row["ma_goc_id"])
    row["can_toi_thieu"] = _lesson_min(row["loai"], land)
    row["tai_lieu"] = None
    if row["tai_lieu_id"]:
        doc = db.execute(text("SELECT id, ten, trang_thai FROM tai_lieu WHERE id = :id"), {"id": row["tai_lieu_id"]}).mappings().first()
        row["tai_lieu"] = dict(doc) if doc else None
    items = list_items(db, bo_de_id)
    rows, parents = {}, {}
    for item in items:
        q = find_question(db, item["cau_hoi_id"])
        rows[q["id"]] = q
        if q["cau_cha_id"] and q["cau_cha_id"] not in parents:
            parents[q["cau_cha_id"]] = find_question(db, q["cau_cha_id"])
    options = list_options(db, list(rows) + list(parents))
    row["cau_hoi"] = [{
        "cau_hoi_id": i["cau_hoi_id"], "thu_tu": i["thu_tu"], "cau_cha_id": rows[i["cau_hoi_id"]]["cau_cha_id"],
        "ky_nang": (parents.get(rows[i["cau_hoi_id"]]["cau_cha_id"]) or rows[i["cau_hoi_id"]])["ky_nang"],
        "cau_hoi": _shape(rows[i["cau_hoi_id"]], options),
    } for i in items]
    row["ngu_lieu"] = {pid: _shape(p, options) for pid, p in parents.items()}
    return row
