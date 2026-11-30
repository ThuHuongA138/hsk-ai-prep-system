from sqlalchemy import text
from sqlalchemy.orm import Session

from app.modules.common.sql_helpers import delete_draft_root_row
from app.modules.questions.repositories.question_rows import (
    delete_question_row,
    exams_using,
    find_question,
    is_answered,
    latest_version,
    list_children,
    mark_approved,
    published_versions,
    set_status,
)
from app.modules.questions.services.errors import ConflictError, NotFoundError
from app.modules.questions.services.question_rules import QuestionRuleError
from app.storage.static_media import UPLOADS_DIR


def _audio_file_exists(rel_path: str) -> bool:
    """Tệp âm thanh có tồn tại thật trong thư mục uploads (chặn đường dẫn vượt ra ngoài)."""
    rel = rel_path.strip().lstrip("/").removeprefix("media/")
    path = (UPLOADS_DIR / rel).resolve()
    return path.is_relative_to(UPLOADS_DIR.resolve()) and path.is_file()


def _check_listening_audio(db: Session, row: dict, children: list[dict], audio_confirmed: bool) -> None:
    """Câu Nghe độc lập (dùng Ôn luyện hoặc Đánh giá đầu vào) phải có tệp âm thanh thật và được
    Giảng viên xác nhận đã nghe kiểm tra (da_kiem_tra_audio = 1) trước khi đăng."""
    if row["ky_nang"] != "nghe" or not (row["dung_on_luyen"] or row["dung_dau_vao"]):
        return
    with_audio = [r for r in [row] + children if r["tep_audio"]]
    if not with_audio:
        raise QuestionRuleError("Câu Nghe cần tải tệp âm thanh trước khi đăng")
    if any(not _audio_file_exists(r["tep_audio"]) for r in with_audio):
        raise QuestionRuleError("Không tìm thấy tệp âm thanh trên máy chủ, hãy tải lại tệp trước khi đăng")
    ids = [r["id"] for r in with_audio]
    marks = ", ".join(f":a{i}" for i in range(len(ids)))
    params = {f"a{i}": v for i, v in enumerate(ids)}
    unverified = db.execute(text(f"SELECT COUNT(*) FROM cau_hoi WHERE id IN ({marks}) AND da_kiem_tra_audio = 0"), params).scalar_one()
    if unverified and not audio_confirmed:
        raise QuestionRuleError("Hãy nghe kiểm tra tệp âm thanh và bấm xác nhận trước khi đăng câu Nghe")
    if unverified:
        db.execute(text(f"UPDATE cau_hoi SET da_kiem_tra_audio = 1 WHERE id IN ({marks}) AND tep_audio IS NOT NULL"), params)


def _load_top(db: Session, cau_hoi_id: int) -> dict:
    row = find_question(db, cau_hoi_id, for_update=True)
    if row is None or row["cau_cha_id"] is not None:
        raise NotFoundError()
    return row


def _family(db: Session, row: dict) -> list[int]:
    return [row["id"]] + [c["id"] for c in list_children(db, row["id"], for_update=True)]


def publish_question(db: Session, cau_hoi_id: int, nguoi_duyet_id: int | None = None, audio_confirmed: bool = False) -> None:
    """Đăng bản nháp (= Giảng viên duyệt); bản đang dùng trước đó chuyển sang đã ẩn (lượt mới dùng bản mới).
    Lượt đang làm và lịch sử vẫn giữ phiên bản cũ đã ghim."""
    try:
        row = _load_top(db, cau_hoi_id)
        if row["trang_thai"] != "nhap":
            raise ConflictError("Chỉ đăng được bản nháp")
        # Câu Nghe do AI soạn chỉ có lời thoại: phải tải tệp âm thanh thật trước khi đăng
        if row["ky_nang"] == "nghe" and row["nguon_noi_dung"] == "soan_voi_ai":
            children = list_children(db, row["id"])
            if not row["tep_audio"] and not any(c["tep_audio"] for c in children):
                raise QuestionRuleError("Câu Nghe soạn với AI cần tải tệp âm thanh thật khớp lời nghe trước khi đăng")
        _check_listening_audio(db, row, list_children(db, row["id"], for_update=True), audio_confirmed)
        for old_id in published_versions(db, row["ma_goc_id"]):
            old = find_question(db, old_id, for_update=True)
            set_status(db, _family(db, old), "da_an")
        set_status(db, _family(db, row), "da_dang")
        if nguoi_duyet_id is not None:  # script nạp dữ liệu không có người duyệt
            mark_approved(db, row["id"], nguoi_duyet_id)
        db.commit()
    except Exception:
        db.rollback()
        raise


def hide_question(db: Session, cau_hoi_id: int) -> None:
    try:
        row = _load_top(db, cau_hoi_id)
        if row["trang_thai"] != "da_dang":
            raise ConflictError("Chỉ ẩn được câu đang đăng")
        set_status(db, _family(db, row), "da_an")
        db.commit()
    except Exception:
        db.rollback()
        raise


def show_question(db: Session, cau_hoi_id: int) -> None:
    try:
        row = _load_top(db, cau_hoi_id)
        if row["trang_thai"] != "da_an":
            raise ConflictError("Chỉ hiện lại được câu đã ẩn")
        if row["phien_ban"] != latest_version(db, row["ma_goc_id"]):
            raise ConflictError("Chỉ hiện lại được phiên bản mới nhất")
        if published_versions(db, row["ma_goc_id"]):
            raise ConflictError("Câu này đã có một phiên bản đang đăng")
        set_status(db, _family(db, row), "da_dang")
        db.commit()
    except Exception:
        db.rollback()
        raise


def delete_draft_question(db: Session, cau_hoi_id: int) -> None:
    try:
        row = _load_top(db, cau_hoi_id)
        if row["trang_thai"] != "nhap":
            raise ConflictError("Chỉ xóa được bản nháp. Câu đã đăng thì dùng Ẩn.")
        family = _family(db, row)
        used = exams_using(db, family)
        if used:
            names = ", ".join(e["ten"] for e in used)
            raise ConflictError(f"Câu đang nằm trong đề: {names}. Gỡ khỏi đề trước khi xóa.")
        if is_answered(db, family):
            raise ConflictError("Câu đã có người làm, không xóa được")
        for cid in family[1:]:
            delete_question_row(db, cid)
        delete_draft_root_row(db, row, lambda: delete_question_row(db, row["id"]))
        db.commit()
    except Exception:
        db.rollback()
        raise
