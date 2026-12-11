from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.modules.auth.repositories.find_user_by_id import find_user_by_id
from app.security.roles import Role
from app.security.token_verifier import verify_access_token

ACTIVE = 1  # 1 = Hoạt động, 0 = Khóa

bearer_scheme = HTTPBearer(auto_error=False)


def _unauthorized() -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Chưa đăng nhập hoặc token không hợp lệ",
        headers={"WWW-Authenticate": "Bearer"},
    )


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> dict:
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise _unauthorized()

    claims = verify_access_token(credentials.credentials)
    if claims is None:
        raise _unauthorized()
    ma_nguoi_dung, phien_ban = claims

    user = find_user_by_id(db, ma_nguoi_dung)
    if user is None:
        raise _unauthorized()
    # Token cấp trước lần khóa / đổi vai trò / đổi mật khẩu gần nhất thì mất hiệu lực.
    # Vẫn trả 401 để giao diện đăng xuất, kèm lý do cụ thể để trang Đăng nhập báo cho người dùng.
    if int(user["phien_ban_phien"]) != phien_ban:
        reason = ("Tài khoản của bạn đã bị khóa. Liên hệ Quản trị viên nếu cần hỗ trợ."
                  if user["trang_thai"] != ACTIVE
                  else "Phiên đăng nhập đã kết thúc vì tài khoản vừa được thay đổi (vai trò hoặc mật khẩu). Hãy đăng nhập lại.")
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=reason,
                            headers={"WWW-Authenticate": "Bearer"})
    if user["trang_thai"] != ACTIVE:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Tài khoản đã bị khóa",
        )
    if user["vai_tro"] == int(Role.HOC_VIEN) and not user["email_da_xac_minh"]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={"ma_loi": "EMAIL_CHUA_XAC_MINH", "thong_bao": "Vui lòng xác minh email trước khi vào học."},
        )

    return {
        "ma_nguoi_dung": user["ma_nguoi_dung"],
        "ho_ten": user["ho_ten"],
        "email": user["email"],
        "vai_tro": user["vai_tro"],
        "email_da_xac_minh": bool(user["email_da_xac_minh"]),
    }