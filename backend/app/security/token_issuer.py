"""Phát hành JWT đăng nhập.

Payload gồm `sub` (mã người dùng), `pv` (phien_ban_phien tại thời điểm cấp), `iat`, `exp`.
Mỗi yêu cầu, `get_current_user` so `pv` với `nguoi_dung.phien_ban_phien`; khi khóa tài khoản,
đổi vai trò, đổi hoặc đặt lại mật khẩu, cột này tăng 1 nên mọi token cũ mất hiệu lực ngay.
"""
from datetime import datetime, timedelta, timezone

import jwt
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core.config import ACCESS_TOKEN_EXPIRE_MINUTES, JWT_ALGORITHM, JWT_SECRET_KEY


def create_access_token(ma_nguoi_dung: int, phien_ban_phien: int) -> str:
    now = datetime.now(timezone.utc)
    payload = {
        "sub": str(ma_nguoi_dung),
        "pv": int(phien_ban_phien),
        "iat": now,
        "exp": now + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES),
    }
    return jwt.encode(payload, JWT_SECRET_KEY, algorithm=JWT_ALGORITHM)


def issue_access_token(db: Session, ma_nguoi_dung: int) -> str:
    """Đọc phien_ban_phien hiện hành của người dùng rồi phát hành token."""
    phien_ban = db.execute(
        text("SELECT phien_ban_phien FROM nguoi_dung WHERE id = :u"), {"u": ma_nguoi_dung}
    ).scalar_one()
    return create_access_token(ma_nguoi_dung, int(phien_ban))
