from fastapi import APIRouter, Depends, Query, Request
from fastapi.responses import FileResponse
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.modules.search.services import pronounce_service, search_service

router = APIRouter(prefix="/tim-kiem")


def _client_ip(request: Request) -> str:
    forwarded = (request.headers.get("x-forwarded-for") or "").split(",")[0].strip()
    return forwarded or (request.client.host if request.client else "anon")


class TranslateSentenceIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    van_ban: str = Field(..., min_length=1, max_length=300)


# Công khai (Khách và người đã đăng nhập): chỉ tra từ vựng đã xuất bản (không lộ đề thi thử — AT17, AT42)
@router.get("")
def search(q: str = Query("", max_length=100), db: Session = Depends(get_db)):
    return search_service.search(db, q)


@router.post("/dich-cau")
def translate_sentence(body: TranslateSentenceIn, request: Request, db: Session = Depends(get_db)):
    pronounce_service.check_rate_limit("dich_cau", _client_ip(request), limit=20, window_sec=60)
    return search_service.translate_sentence(db, body.van_ban)


@router.get("/phat-am")
async def pronounce(request: Request, text: str = Query(..., min_length=1, max_length=200)):
    pronounce_service.check_rate_limit("phat_am", _client_ip(request), limit=90, window_sec=60)
    mp3_path = await pronounce_service.get_or_create_mp3(text)
    return FileResponse(
        mp3_path,
        media_type="audio/mpeg",
        headers={"Cache-Control": "public, max-age=86400"},
    )
