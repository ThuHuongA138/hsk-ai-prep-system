"""Lưu lịch sử Hỏi Xiang vào CSDL (bảng tin_nhan gắn trực tiếp với cau_tra_loi).

- Tin nhắn mới nối tiếp theo thứ tự thời gian trên cùng `cau_tra_loi_id`.
- Chỉ ghi sau khi AI đã trả lời xong, trong một giao dịch ngắn riêng (không giữ khóa CSDL trong lúc chờ AI).
- Lỗi khi lưu không làm hỏng câu trả lời đã gửi cho học viên (chỉ bỏ qua việc lưu).
"""
import logging

from sqlalchemy import text
from sqlalchemy.orm import Session

log = logging.getLogger(__name__)
MAX_STORED_CHARS = 4000


def save_exchange(db: Session, luot_id: int, cau_hoi_id: int, question: str, reply: str) -> None:
    """Ghi 1 tin của học viên và 1 tin trả lời của Xiang gắn với câu trả lời tương ứng."""
    question = (question or "").strip()[:MAX_STORED_CHARS]
    reply = (reply or "").strip()[:MAX_STORED_CHARS]
    if not question or not reply:
        return
    try:
        answer_id = db.execute(
            text("SELECT id FROM cau_tra_loi WHERE luot_lam_id = :l AND cau_hoi_id = :q ORDER BY id LIMIT 1"),
            {"l": luot_id, "q": cau_hoi_id},
        ).scalar()
        if answer_id is None:
            db.rollback()
            return
        db.execute(
            text("""INSERT INTO tin_nhan_hoi_xiang (cau_tra_loi_id, vai, noi_dung)
                    VALUES (:a, 'hoc_vien', :q), (:a, 'xiang', :r)"""),
            {"a": answer_id, "q": question, "r": reply},
        )
        db.commit()
    except Exception:  # pragma: no cover - chỉ ghi log, không chặn câu trả lời
        db.rollback()
        log.exception("Không lưu được lịch sử Hỏi Xiang (luot=%s, cau=%s)", luot_id, cau_hoi_id)


def last_student_message(history: list[dict]) -> str:
    for m in reversed(history or []):
        if m.get("vai") == "hoc_vien" and str(m.get("noi_dung", "")).strip():
            return str(m["noi_dung"])
    return ""
