import jwt

from app.core.config import JWT_ALGORITHM, JWT_SECRET_KEY


def verify_access_token(token: str) -> tuple[int, int] | None:
    """Trả (ma_nguoi_dung, phien_ban_phien) nếu chữ ký và hạn token hợp lệ, ngược lại trả None."""
    try:
        payload = jwt.decode(
            token,
            JWT_SECRET_KEY,
            algorithms=[JWT_ALGORITHM],
            options={"require": ["sub", "pv", "iat", "exp"]},
        )
        ma_nguoi_dung = int(payload["sub"])
        phien_ban = int(payload["pv"])
    except (jwt.PyJWTError, TypeError, ValueError, KeyError):
        return None
    if ma_nguoi_dung <= 0 or phien_ban < 0:
        return None
    return ma_nguoi_dung, phien_ban
