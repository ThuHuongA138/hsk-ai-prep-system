from sqlalchemy import text
from sqlalchemy.orm import Session

from app.modules.auth.repositories._cols import USER_COLUMNS


def find_user_by_email(db: Session, email: str, *, for_update: bool = False) -> dict | None:
    lock = " FOR UPDATE" if for_update else ""
    row = db.execute(
        text(f"""
            SELECT {USER_COLUMNS}, mat_khau_bam, email_xac_minh_luc
            FROM nguoi_dung
            WHERE email = :email{lock}
        """),
        {"email": email},
    ).mappings().first()
    return dict(row) if row else None
