"""Kiểm tra trùng lặp nội dung khi soạn câu."""
from fastapi import APIRouter, Depends
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.modules.questions.services.quality_service import find_similar
from app.security.require_lecturer import require_lecturer

router = APIRouter(prefix="/giang-vien")


class SimilarIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    noi_dung: str = Field(..., max_length=5000)
    cap_do_id: int = Field(..., ge=1)
    dang: str = Field(..., max_length=20)
    bo_qua_ma_goc: int | None = Field(None, ge=1)  # khi sửa câu: không so với chính nó


@router.post("/cau-hoi-trung")
def post_similar(body: SimilarIn, db: Session = Depends(get_db), _lecturer: dict = Depends(require_lecturer)):
    return {"trung_lap": find_similar(db, [body.model_dump()])[0]}
