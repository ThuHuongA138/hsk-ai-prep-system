# Nhận yêu cầu đăng nhập từ frontend, kiểm tra email và mật khẩu, trả về token và thông tin người dùng.
# Chặn dò mật khẩu: quá 5 lần sai / 15 phút theo email (20 lần theo IP) thì trả 429 kèm Retry-After.

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.modules.auth.schemas.login_request import LoginRequest
from app.modules.auth.schemas.login_response import LoginResponse
from app.modules.auth.services import login_throttle
from app.modules.auth.services.authenticate_user import (
    AccountLockedError,
    EmailNotVerifiedError,
    InvalidCredentialsError,
    authenticate_user,
)
from app.security.client_ip import get_client_ip
from app.security.email_identity import normalize_email
from app.security.token_issuer import issue_access_token

router = APIRouter()


@router.post("/auth/login", response_model=LoginResponse)
def login(body: LoginRequest, request: Request, db: Session = Depends(get_db)):
    email_key = normalize_email(body.email)
    ip = get_client_ip(request)
    wait = login_throttle.retry_after_seconds(email_key, ip)
    if wait is not None:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=f"Bạn đã nhập sai quá nhiều lần. Vui lòng thử lại sau {max(1, wait // 60)} phút.",
            headers={"Retry-After": str(wait)},
        )
    try:
        user = authenticate_user(db, body.email, body.password)
    except InvalidCredentialsError:
        login_throttle.record_failure(email_key, ip)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Email hoặc mật khẩu không đúng. Nếu bạn đã đăng ký bằng Google, hãy chọn Đăng nhập với Google.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    except AccountLockedError:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Tài khoản đã bị khóa",
        )
    except EmailNotVerifiedError:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={
                "ma_loi": "EMAIL_CHUA_XAC_MINH",
                "thong_bao": (
                    "Email của bạn chưa được xác minh. Hãy mở liên kết xác minh trong hộp thư "
                    "(kiểm tra cả mục Spam) hoặc gửi lại liên kết bên dưới."
                ),
            },
        )
    login_throttle.reset(email_key)
    return LoginResponse(
        access_token=issue_access_token(db, user["ma_nguoi_dung"]),
        user=user,
    )
