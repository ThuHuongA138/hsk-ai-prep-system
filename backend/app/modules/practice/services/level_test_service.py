"""Tra cứu lượt kiểm tra cấp cũ. Các lượt mới dùng phòng Thi thử hoặc Vượt chủ đề."""

from sqlalchemy import text
from sqlalchemy.orm import Session

from app.modules.common.service_errors import NotFoundError, RuleError
from app.modules.practice.services import path_view

ONE_TRY_MSG = "Hôm nay bạn đã làm bài kiểm tra này. Hãy ôn thêm rồi quay lại vào ngày mai"


def _open_attempt(db: Session, uid: int, kind: str, cap_do_id: int, skill: str) -> int | None:
    return db.execute(
        text("""SELECT id FROM luot_lam WHERE nguoi_dung_id = :u AND loai_boc_cau = :t AND cap_do_id = :c AND ky_nang = :k
                AND trang_thai = 'dang_lam' ORDER BY id DESC LIMIT 1"""),
        {"u": uid, "t": kind, "c": cap_do_id, "k": skill},
    ).scalar_one_or_none()


def start(db: Session, uid: int, kind: str, cap_do_id: int, skill: str) -> int:
    if kind not in ("bat_dau_cap", "vuot_chang") or skill not in path_view.SKILLS:
        raise NotFoundError()
    attempt_id = _open_attempt(db, uid, kind, cap_do_id, skill)
    if attempt_id is not None:
        return int(attempt_id)
    raise RuleError("Hoàn thành Ôn luyện và đạt Thi thử ở cấp hiện tại để lên cấp")
