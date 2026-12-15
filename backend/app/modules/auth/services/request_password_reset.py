import logging

from sqlalchemy.orm import Session

from app.core.auth_config import AUTH_RESEND_MIN_SECONDS, AUTH_TOKEN_TTL_MINUTES
from app.database.session import SessionLocal
from app.integrations.email.smtp_sender import EmailSendError
from app.modules.auth.repositories.find_user_by_email import find_user_by_email
from app.modules.auth.repositories.save_account_token import issue_account_token
from app.modules.auth.services.enforce_request_limit import check_and_record_request
from app.modules.auth.services.send_password_reset_email import (
    send_google_account_notice,
    send_password_reset_email,
)
from app.security.email_identity import normalize_email
from app.security.one_time_token import generate_token

logger = logging.getLogger(__name__)

ACTIVE = 1  # 1 = Hoạt động, 0 = Khóa
PURPOSE = "dat_lai_mat_khau"

GENERIC_MESSAGE = (
    "Nếu email phù hợp, bạn sẽ nhận được hướng dẫn đặt lại mật khẩu. "
    "Hãy kiểm tra cả thư mục Spam; nếu chưa nhận được, "
    f"có thể yêu cầu lại sau {AUTH_RESEND_MIN_SECONDS} giây."
)


def request_password_reset(db: Session, email: str, dia_chi_ip: str) -> dict:
    """Kiểm tra hạn mức trước khi lên lịch gửi nền."""
    email = normalize_email(email)
    check_and_record_request(db, PURPOSE, email, dia_chi_ip)  # Tự commit; lỗi giới hạn ném ra
    return {"message": GENERIC_MESSAGE, "email": email}


def deliver_password_reset_email(email: str) -> None:
    with SessionLocal() as db:
        user = find_user_by_email(db, email, for_update=True)
        if user is None or user["trang_thai"] != ACTIVE:
            return
        try:
            if not user["mat_khau_bam"]:
                db.rollback()
                send_google_account_notice(user["email"], user["ho_ten"])
                return
            token, bam_token = generate_token()
            send_password_reset_email(user["email"], user["ho_ten"], token)
        except EmailSendError:
            logger.warning("Gửi email đặt lại mật khẩu thất bại, ma_nguoi_dung=%s", user["ma_nguoi_dung"])
            return
        issue_account_token(db, user["ma_nguoi_dung"], PURPOSE, bam_token, AUTH_TOKEN_TTL_MINUTES)
        db.commit()
