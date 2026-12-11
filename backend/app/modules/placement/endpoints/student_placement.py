"""Các điểm cuối HTTP (FastAPI Endpoints) cho Đánh giá trình độ đầu vào 11 câu của Học viên.

- Vai trò: Nhận HTTP request từ Frontend, kiểm tra xác thực vai trò Học viên (`require_student`),
  validate dữ liệu đầu vào bằng Pydantic rồi ủy quyền cho `placement_service` và `placement_analyzer`.
"""
from fastapi import APIRouter, Depends, HTTPException, Path, status
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.modules.ai_tutor.services import stateless_tutor
from app.modules.ai_tutor.services.conversation_store import last_student_message, save_exchange
from app.modules.common.schemas import ChatTurnIn as XiangMessage
from app.modules.common.service_errors import run_service
from app.modules.placement.services import placement_analyzer, placement_service
from app.security.require_student import require_student

router = APIRouter(prefix="/danh-gia-dau-vao")
_NOT_FOUND = "Không tìm thấy phiên đánh giá đầu vào"


class StepSubmitIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    cau_hoi_id: int = Field(..., ge=1)
    phuong_an_chon_id: int | None = Field(None, ge=1)
    van_ban: str | None = Field(None, max_length=2000)
    bo_qua: bool = False
    thoi_gian_lam_giay: int | None = Field(None, ge=0, le=3600)


class AudioErrorIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    cau_hoi_id: int = Field(..., ge=1)


class TargetGoalIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    cap_do_id: int | None = Field(None, ge=1)


class PlacementAskIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    cau_hoi_id: int = Field(..., ge=1)
    tin_nhan: list[XiangMessage] = Field(..., min_length=1, max_length=20)


@router.get("/trang-thai")
def status_gate(db: Session = Depends(get_db), student: dict = Depends(require_student)):
    return placement_service.entry_gate(db, student["ma_nguoi_dung"])


@router.post("/bat-dau")
def start(db: Session = Depends(get_db), student: dict = Depends(require_student)):
    luot_id = run_service(lambda: placement_service.start_placement(db, student["ma_nguoi_dung"]))
    return {"luot_id": luot_id}


@router.post("/bo-qua")
def skip_all(db: Session = Depends(get_db), student: dict = Depends(require_student)):
    luot_id = run_service(lambda: placement_service.skip_placement(db, student["ma_nguoi_dung"]))
    return {"luot_id": luot_id, "bo_qua": True}


@router.post("/de-sau")
def defer(db: Session = Depends(get_db), student: dict = Depends(require_student)):
    placement_service.defer_placement(db, student["ma_nguoi_dung"])
    return {"da_luu": True}


@router.get("/luot/{luot_id}")
def get_attempt(luot_id: int = Path(..., ge=1), db: Session = Depends(get_db), student: dict = Depends(require_student)):
    return run_service(lambda: placement_service.get_session(db, luot_id, student["ma_nguoi_dung"]), _NOT_FOUND)


@router.post("/luot/{luot_id}/tra-loi")
def answer_step(
    body: StepSubmitIn,
    luot_id: int = Path(..., ge=1),
    db: Session = Depends(get_db),
    student: dict = Depends(require_student),
):
    return run_service(lambda: placement_service.submit_step(db, luot_id, student["ma_nguoi_dung"], body), _NOT_FOUND)


@router.post("/luot/{luot_id}/bao-loi-am-thanh")
def report_audio_error(
    body: AudioErrorIn,
    luot_id: int = Path(..., ge=1),
    db: Session = Depends(get_db),
    student: dict = Depends(require_student),
):
    return run_service(
        lambda: placement_service.report_broken_audio(db, luot_id, student["ma_nguoi_dung"], body.cau_hoi_id),
        _NOT_FOUND,
    )


@router.post("/luot/{luot_id}/phan-tich")
def run_analysis(luot_id: int = Path(..., ge=1), db: Session = Depends(get_db), student: dict = Depends(require_student)):
    return run_service(lambda: placement_analyzer.analyze_placement(db, luot_id, student["ma_nguoi_dung"]), _NOT_FOUND)


@router.get("/luot/{luot_id}/ket-qua")
def get_result(luot_id: int = Path(..., ge=1), db: Session = Depends(get_db), student: dict = Depends(require_student)):
    return run_service(lambda: placement_analyzer.get_placement_result(db, luot_id, student["ma_nguoi_dung"]), _NOT_FOUND)


@router.post("/luot/{luot_id}/hoi-xiang")
def ask_placement_xiang(
    body: PlacementAskIn,
    luot_id: int = Path(..., ge=1),
    db: Session = Depends(get_db),
    student: dict = Depends(require_student),
):
    uid = student["ma_nguoi_dung"]
    context = run_service(
        lambda: placement_service.placement_question_context(db, luot_id, uid, body.cau_hoi_id),
        _NOT_FOUND,
    )
    db.close()
    try:
        reply = stateless_tutor.ask(f"hv:{uid}", context, [m.model_dump() for m in body.tin_nhan])
    except ValueError as error:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(error))
    except stateless_tutor.QuotaLimitError as error:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=error.message,
            headers={"Retry-After": str(error.retry_after)},
        )
    except stateless_tutor.AiNotConfiguredError:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail="Xiang chưa được cấu hình")
    except stateless_tutor.AiProviderError:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail="Xiang đang bận, thử lại sau nhé")
    save_exchange(db, luot_id, body.cau_hoi_id, last_student_message([m.model_dump() for m in body.tin_nhan]), reply)
    return {"tra_loi": reply}


@router.put("/muc-tieu")
def update_goal(body: TargetGoalIn, db: Session = Depends(get_db), student: dict = Depends(require_student)):
    return run_service(
        lambda: placement_service.save_target_level(db, student["ma_nguoi_dung"], body.cap_do_id)
    )
