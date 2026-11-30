from fastapi import Depends
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.modules.common.service_errors import run_service
from app.security.require_student import require_student


def require_placed_student(db: Session = Depends(get_db), student: dict = Depends(require_student)) -> dict:
    """Học viên đã qua cổng Đánh giá đầu vào (hoặc là học viên cũ có tiến độ học); chưa qua thì 409."""
    from app.modules.placement.services.placement_service import require_placement_done  # tránh import vòng

    run_service(lambda: require_placement_done(db, student["ma_nguoi_dung"]))
    return student
