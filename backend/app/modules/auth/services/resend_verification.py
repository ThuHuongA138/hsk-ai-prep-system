import logging

from sqlalchemy.orm import Session

from app.core.auth_config import AUTH_RESEND_MIN_SECONDS, AUTH_TOKEN_TTL_MINUTES
from app.database.session import SessionLocal
from app.integrations.email.smtp_sender import EmailSendError
from app.modules.auth.repositories.find_user_by_email import find_user_by_email
from app.modules.auth.repositories.save_account_token import issue_account_token
from app.modules.auth.services.enforce_request_limit import check_and_record_request
from app.modules.auth.services.send_verification_email import send_verification_email
from app.security.email_identity import normalize_email
from app.security.one_time_token import generate_token

logger = logging.getLogger(__name__)
ACTIVE = 1  # 1 = Hoạt động, 0 = Khóa

GENERIC_MESSAGE = (
    "Nếu tài khoản đang chờ xác minh, bạn sẽ nhận được liên kết xác minh. "
    "Hãy kiểm tra cả thư mục Spam; nếu chưa nhận được, "
    f"có thể gửi lại sau {AUTH_RESEND_MIN_SECONDS} giây."
)


def resend_verification(db: Session, email: str, dia_chi_ip: str) -> dict:
    """Kiểm tra hạn mức trước khi lên lịch gửi nền."""
    email = normalize_email(email)
    check_and_record_request(db, "xac_minh_email", email, dia_chi_ip)  # Tự commit; lỗi giới hạn ném ra
    return {"message": GENERIC_MESSAGE, "email": email}


def deliver_resend_verification(email: str) -> None:
    with SessionLocal() as db:
        user = find_user_by_email(db, email, for_update=True)
        if user is None or user["trang_thai"] != ACTIVE or user["email_xac_minh_luc"] is not None:
            return
        token, bam_token = generate_token()
        try:
            send_verification_email(user["email"], user["ho_ten"], token)
        except EmailSendError:
            logger.warning("Gửi lại email xác minh thất bại, ma_nguoi_dung=%s", user["ma_nguoi_dung"])
            return
        # Giữ khóa tài khoản đến khi lưu liên kết đã gửi thành công.
        issue_account_token(db, user["ma_nguoi_dung"], "xac_minh_email", bam_token, AUTH_TOKEN_TTL_MINUTES)
        db.commit()
