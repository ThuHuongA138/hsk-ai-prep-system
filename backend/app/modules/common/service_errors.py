"""Lỗi nghiệp vụ dùng chung và cách đổi sang mã HTTP cho toàn hệ thống."""
from fastapi import HTTPException, status


class NotFoundError(Exception):
    pass


class ConflictError(Exception):
    """Thao tác không hợp lệ với trạng thái hiện tại (trả 409 kèm thông báo)."""

    def __init__(self, message: str):
        super().__init__(message)
        self.message = message


class RuleError(Exception):
    """Vi phạm quy tắc nghiệp vụ hoặc dữ liệu không hợp lệ (trả 422 kèm thông báo)."""

    def __init__(self, message: str):
        super().__init__(message)
        self.message = message


__all__ = ["ConflictError", "NotFoundError", "RuleError", "run_service"]


def run_service(action, not_found: str = "Không tìm thấy dữ liệu"):
    try:
        return action()
    except NotFoundError:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=not_found)
    except RuleError as error:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=error.message)
    except ConflictError as error:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=error.message)
