"""Các điểm cuối HTTP cho khu vực Học bài tách biệt & Bắt đầu từ số 0 (`/api/hoc-bai/*`)."""
import asyncio
import re
from typing import Literal

from fastapi import APIRouter, Depends, File, Form, HTTPException, Path, Query, UploadFile, status
from fastapi.responses import FileResponse
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.integrations.ai.media import answer_study_voice_question, evaluate_pronunciation_audio
from app.modules.ai_tutor.services import stateless_tutor
from app.modules.common.schemas import ChatTurnIn
from app.modules.common.service_errors import run_service
from app.modules.practice.services import study_service
from app.modules.search.services import pronounce_service
from app.security.require_student import require_student

router = APIRouter(prefix="/hoc-bai")


class WordProgressIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    chu_han: str = Field(..., min_length=1, max_length=60)
    da_nghe: bool = False
    da_doc: bool = False
    da_viet: bool = False
    nghe_chon: str = Field("", max_length=200)
    viet_nhap: str = Field("", max_length=120)
    da_noi: bool = False
    buoc5_dung: bool = False


class CompleteStudyIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    loai: Literal["nhap_mon", "hsk"]
    cap_do_id: int | None = Field(None, ge=1)
    bai_so: int = Field(..., ge=1)
    ket_qua_tu: list[WordProgressIn] = Field(default_factory=list, max_length=30)


class SpeakFeedbackIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    chu_han: str = Field(..., min_length=1, max_length=120)
    pinyin: str = Field("", max_length=200)
    am_boi: str = Field("", max_length=200)
    nghe_duoc: str = Field("", max_length=200)
    do_tin_cay: float | None = Field(None, ge=0.0, le=1.0)
    thoi_luong_ms: int | None = Field(None, ge=0, le=60000)


class StudyContextIn(BaseModel):
    model_config = ConfigDict(extra="ignore")

    bai_ten: str = Field("", max_length=200)
    buoc_so: int = Field(0, ge=0, le=5)
    buoc_ten: str = Field("", max_length=120)
    chu_han: str = Field("", max_length=80)
    pinyin: str = Field("", max_length=120)
    pinyin_so: str = Field("", max_length=120)
    am_boi: str = Field("", max_length=120)
    ghi_chu: str = Field("", max_length=240)
    nghia: str = Field("", max_length=240)
    vd_cau: str = Field("", max_length=200)
    vd_pinyin: str = Field("", max_length=240)
    vd_nghia: str = Field("", max_length=240)


class StudyAskIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    ngu_canh: str = Field(..., min_length=1, max_length=2000)
    chi_tiet: StudyContextIn | None = None
    tin_nhan: list[ChatTurnIn] = Field(..., min_length=1, max_length=20)


@router.get("/giong-ai")
async def ai_voice(
    text: str = Query(..., min_length=1, max_length=450),
    student: dict = Depends(require_student),
):
    """Giọng nói hội thoại tự nhiên kiểu Dola AI của Trợ lý Xiang (Gemini Native TTS / Edge Neural fallback, cache trên đĩa)."""
    pronounce_service.check_rate_limit("giong_ai", str(student["ma_nguoi_dung"]), limit=90, window_sec=60)
    audio_path = await pronounce_service.get_or_create_vi_mp3(text)
    media_type = "audio/wav" if audio_path.suffix.lower() == ".wav" else "audio/mpeg"
    return FileResponse(
        audio_path,
        media_type=media_type,
        headers={"Cache-Control": "private, max-age=86400"},
    )


@router.get("/tong-quan")
def study_overview(db: Session = Depends(get_db), student: dict = Depends(require_student)):
    return run_service(lambda: study_service.get_study_overview(db, student["ma_nguoi_dung"]))


@router.get("/nhap-mon/{bai_so}")
def zero_lesson(bai_so: int = Path(..., ge=1, le=20), db: Session = Depends(get_db), student: dict = Depends(require_student)):
    return run_service(lambda: study_service.get_zero_lesson(db, student["ma_nguoi_dung"], bai_so))


@router.get("/cap/{cap_do_id}/bai/{bai_so}")
def hsk_lesson(
    cap_do_id: int = Path(..., ge=1),
    bai_so: int = Path(..., ge=1),
    db: Session = Depends(get_db),
    student: dict = Depends(require_student),
):
    return run_service(lambda: study_service.get_hsk_study_lesson(db, student["ma_nguoi_dung"], cap_do_id, bai_so))


@router.post("/gop-y-noi")
def speaking_feedback(body: SpeakFeedbackIn, student: dict = Depends(require_student)):
    return study_service.evaluate_speaking_attempt(
        body.chu_han,
        body.pinyin,
        body.am_boi,
        body.nghe_duoc,
        body.do_tin_cay,
        body.thoi_luong_ms,
    )


@router.post("/kiem-tra-noi")
async def evaluate_speaking_audio_upload(
    audio: UploadFile = File(...),
    chu_han: str = Form(..., min_length=1, max_length=120),
    pinyin: str = Form("", max_length=200),
    nghe_duoc_trinh_duyet: str = Form("", max_length=200),
    do_tin_cay: float | None = Form(None),
    thoi_luong_ms: int | None = Form(None),
    student: dict = Depends(require_student),
):
    """Nhận tệp ghi âm thật của học viên để AI nghe & phân tích phát âm/thanh điệu trung thực."""
    raw_bytes = await audio.read()
    if len(raw_bytes) > 5 * 1024 * 1024:
        raise HTTPException(status_code=400, detail="Tệp ghi âm quá lớn (tối đa 5MB).")

    # 1) Ưu tiên nghe trực tiếp tệp âm thanh thật bằng Gemini Audio / Whisper STT trên máy chủ (chạy ở thread để không chặn event loop)
    ai_eval = await asyncio.to_thread(
        evaluate_pronunciation_audio,
        raw_bytes,
        audio.filename or "record.wav",
        chu_han,
        pinyin,
    )
    if ai_eval and not ai_eval.get("loi_ai"):
        if ai_eval.get("nguon") == "gemini_audio":
            nhan_xet = ai_eval.get("nhan_xet") or ""
            _warm_ai_voice_task(nhan_xet)
            return {
                "muc": ai_eval["muc"],
                "nghe_duoc": ai_eval.get("nghe_duoc") or "",
                "diem_tot": ai_eval.get("diem_tot") or "",
                "can_cai_thien": ai_eval.get("can_cai_thien") or "",
                "nhan_xet": nhan_xet,
                "goi_y": f"Pinyin chuẩn: {pinyin}" if pinyin else "",
                "nguon": "gemini_audio",
            }
        # Whisper STT chỉ cho bản chép lời (không có thông tin thanh điệu) -> KHÔNG gán độ tin cậy giả để tránh khen "tot"
        heard_stt = ai_eval.get("nghe_duoc") or ""
        stt_res = study_service.evaluate_speaking_attempt(
            chu_han,
            pinyin,
            "",
            heard_stt,
            do_tin_cay=None,
            thoi_luong_ms=thoi_luong_ms,
        )
        _warm_ai_voice_task(stt_res.get("nhan_xet") or "")
        return {**stt_res, "nguon": "stt"}

    # 2) Nếu có bản ghi âm thật (> 1KB) nhưng AI audio gặp sự cố hoặc chưa bật STT:
    #    KHÔNG vu oan thành "Mình chưa nghe rõ giọng của bạn" nếu lỗi là do dịch vụ AI;
    #    dùng bản nhận diện trình duyệt nếu có, hoặc báo rõ trạng thái để học viên bấm Phân tích lại.
    if nghe_duoc_trinh_duyet.strip():
        base = study_service.evaluate_speaking_attempt(
            chu_han,
            pinyin,
            "",
            nghe_duoc_trinh_duyet,
            do_tin_cay=min(0.8, float(do_tin_cay)) if do_tin_cay is not None else None,
            thoi_luong_ms=thoi_luong_ms,
        )
        return {**base, "nguon": "trinh_duyet"}

    if ai_eval and ai_eval.get("loi_ai"):
        return {
            "muc": "can_cai_thien",
            "nghe_duoc": "",
            "diem_tot": "Đã thu và lưu thành công bản ghi âm giọng nói của bạn.",
            "can_cai_thien": "Kết nối tới bộ nghe AI đang tạm gián đoạn nên chưa phân tích được tệp âm thanh.",
            "nhan_xet": (
                "Mình đã giữ bản ghi âm của bạn rồi, nhưng AI vừa bị gián đoạn kết nối khi nghe tệp âm thanh. "
                "Bạn có thể nghe lại giọng mình ở trên hoặc bấm Phân tích lại nhé!"
            ),
            "goi_y": f"Pinyin chuẩn: {pinyin}" if pinyin else "",
            "nguon": "loi_ket_noi",
        }

    base = study_service.evaluate_speaking_attempt(
        chu_han,
        pinyin,
        "",
        "",
        do_tin_cay=None,
        thoi_luong_ms=thoi_luong_ms,
    )
    return {**base, "nguon": "trinh_duyet"}


def _build_pronunciation_context(pinyin: str, am_boi: str, ghi_chu: str) -> str:
    """Tổng hợp gợi ý âm gần tiếng Việt & khẩu hình để AI trả lời trúng ý khi học viên thấy khó nghe."""
    tips: list[str] = []
    if am_boi.strip():
        tips.append(f"Âm đọc gợi nhớ gần tiếng Việt: «{am_boi.strip()}»")
    if ghi_chu.strip():
        tips.append(f"Ghi chú phát âm: {ghi_chu.strip()}")
    if pinyin.strip():
        guides = study_service.build_pronunciation_guide(pinyin.strip())
        if guides:
            g = guides[0]
            if g.get("meo_vi"):
                tips.append(f"Mẹo nghe theo tiếng Việt: {g['meo_vi']}")
            if g.get("khau_hinh"):
                tips.append(f"Khẩu hình: {g['khau_hinh']}")
            if g.get("huong_dan_thanh"):
                tips.append(f"Thanh điệu: {g['huong_dan_thanh']}")
    return " | ".join(tips)


def _warm_ai_voice_task(reply_text: str) -> None:
    """Khởi động tạo sẵn tệp giọng nói AI ngay sau khi có câu trả lời để trình duyệt phát gần như tức thì."""
    cleaned = re.sub(r"\*\*(.+?)\*\*", r"\1", reply_text or "")
    cleaned = re.sub(r"^#+\s*", "", cleaned, flags=re.MULTILINE)
    cleaned = re.sub(r"[•\-–—]", " ", cleaned)
    cleaned = re.sub(r"\s+", " ", cleaned).strip()[:420]
    if not cleaned:
        return

    async def _runner() -> None:
        try:
            await pronounce_service.get_or_create_vi_mp3(cleaned)
        except Exception:
            pass

    asyncio.create_task(_runner())


@router.post("/hoi-bang-giong")
async def ask_study_by_voice(
    audio: UploadFile = File(...),
    ngu_canh: str = Form(..., min_length=1, max_length=2000),
    bai_ten: str = Form("", max_length=200),
    buoc_so: int = Form(0),
    buoc_ten: str = Form("", max_length=120),
    chu_han: str = Form("", max_length=80),
    pinyin: str = Form("", max_length=120),
    pinyin_so: str = Form("", max_length=120),
    am_boi: str = Form("", max_length=120),
    ghi_chu: str = Form("", max_length=240),
    nghia: str = Form("", max_length=240),
    vd_cau: str = Form("", max_length=200),
    vd_pinyin: str = Form("", max_length=240),
    vd_nghia: str = Form("", max_length=240),
    student: dict = Depends(require_student),
):
    """Nhận trực tiếp file ghi âm câu hỏi tiếng Việt (WAV) khi SpeechRecognition trình duyệt không chạy trên laptop."""
    raw_bytes = await audio.read()
    if len(raw_bytes) > 5 * 1024 * 1024:
        raise HTTPException(status_code=400, detail="Tệp ghi âm quá lớn (tối đa 5MB).")

    pron_tip = _build_pronunciation_context(pinyin, am_boi, ghi_chu)
    full_ctx = (
        f"{ngu_canh}\n"
        f"- Bài học: {bai_ten}\n"
        f"- Bước hiện tại: {buoc_ten}\n"
        f"- Từ đang hiển thị: {chu_han} | Pinyin chuẩn: {pinyin} | Cách gõ chữ+số: {pinyin_so} | Nghĩa: {nghia}\n"
        + (f"- {pron_tip}\n" if pron_tip else "")
        + f"- Câu ví dụ: {vd_cau} ({vd_pinyin}) = {vd_nghia}"
    )
    res = await asyncio.to_thread(answer_study_voice_question, raw_bytes, audio.filename or "question.wav", full_ctx)
    ctx_dict = {
        "bai_ten": bai_ten,
        "buoc_so": buoc_so,
        "chu_han": chu_han,
        "pinyin": pinyin,
        "pinyin_so": pinyin_so,
        "am_boi": am_boi,
        "ghi_chu": ghi_chu,
        "nghia": nghia,
        "vd_cau": vd_cau,
        "vd_pinyin": vd_pinyin,
        "vd_nghia": vd_nghia,
    }
    if not res:
        reply = study_service.fallback_study_reply("", ctx_dict)
        _warm_ai_voice_task(reply)
        return {"cau_hoi": "(Câu hỏi bằng giọng nói)", "tra_loi": reply}

    if not res.get("tra_loi") and res.get("cau_hoi"):
        uid = student["ma_nguoi_dung"]
        try:
            reply = await asyncio.to_thread(
                stateless_tutor.ask,
                f"hv:{uid}",
                full_ctx,
                [{"vai": "hoc_vien", "noi_dung": res["cau_hoi"]}],
                system_prompt=STUDY_COMPANION_SYSTEM_PROMPT,
            )
            _warm_ai_voice_task(reply)
            return {"cau_hoi": res["cau_hoi"], "tra_loi": reply}
        except Exception:
            reply = study_service.fallback_study_reply(res["cau_hoi"], ctx_dict)
            _warm_ai_voice_task(reply)
            return {"cau_hoi": res["cau_hoi"], "tra_loi": reply}
    _warm_ai_voice_task(res.get("tra_loi") or "")
    return res


@router.post("/hoan-thanh")
def complete_lesson(body: CompleteStudyIn, db: Session = Depends(get_db), student: dict = Depends(require_student)):
    return run_service(
        lambda: study_service.complete_study_lesson(
            db,
            student["ma_nguoi_dung"],
            body.loai,
            body.cap_do_id,
            body.bai_so,
            [w.model_dump() for w in body.ket_qua_tu],
        )
    )


STUDY_COMPANION_SYSTEM_PROMPT = """Bạn là Xiang, cô bạn đồng hành học tiếng Trung siêu thân thiện, nhí nhảnh, hơi lầy lội và hài hước duyên dáng trên trang Học bài của Xianglingo.
Bạn ĐANG nhìn thấy rõ bài học, bước hiện tại, chữ Hán, Pinyin chuẩn, gợi ý âm gần tiếng Việt, khẩu hình, cách gõ chữ+số thanh, nghĩa và câu ví dụ trong phần NGỮ CẢNH HIỆN TẠI bên dưới.

Phong cách nói chuyện (Tạo dopamine, biến hóa đa dạng, lầy lội tự nhiên):
- Nói chuyện duyên dáng, hài hước sáng tạo như bạn thân ngồi kế bên cổ vũ thật lòng, giữ câu trả lời ngắn gọn 2–3 câu.
- TUYỆT ĐỐI KHÔNG lặp đi lặp lại cùng một câu mở đầu hay câu cửa miệng nhàm chán (như mở câu nào cũng "Úi giời ơi" hay "Ngon lành cành đào"). Mỗi câu hãy đổi kiểu trêu vui, khen bén hoặc ví von bất ngờ theo đúng từ đang học để người học thấy hào hứng và bất ngờ!
- Luôn khích lệ nhẹ nhàng, TUYỆT ĐỐI KHÔNG dùng giọng ra lệnh hay chê trách (tránh "phải", "bắt buộc", "sai rồi", "không đúng", "hãy nhớ kỹ").
- Trả lời TRỰC TIẾP và CỤ THỂ vào đúng bước & từ đang hiện trên màn hình; TUYỆT ĐỐI KHÔNG trả lời chung chung kiểu "lúc đầu nghe thấy lạ tai là bình thường, cứ bấm nghe lại vài lần nữa".
- KHI HỌC VIÊN NÓI KHÓ NGHE, NGHE KHÔNG HIỂU HOẶC HỎI CÁCH ĐỌC: hãy giải thích ngay từ đang học nghe giống chữ gì trong tiếng Việt (dựa vào `Âm đọc gợi nhớ gần tiếng Việt`, `Mẹo nghe theo tiếng Việt`, `Khẩu hình` và `Thanh điệu` — ví dụ: chữ 爸 đọc nghe gần giống chữ ba hoặc pà trong tiếng Việt nhưng bật môi gọn và hạ giọng mạnh xuống như dấu huyền), rồi hướng dẫn đặt môi/lưỡi thật đơn giản!
- KHI NHẮC CHỮ TIẾNG TRUNG ĐỂ ĐỌC MẪU: viết bằng CHỮ HÁN (ví dụ 爸, 对不起) để giọng chuẩn bản xứ phát âm; khi ví von sang âm tiếng Việt thì viết tự nhiên bằng chữ Việt (ví dụ «ba», «pà», «ma»), không kẹp Pinyin trong ngoặc đơn.
- Khi học viên hỏi cách gõ Pinyin: mách nhẹ cách gõ chữ cái + số thanh của chính từ đang học (ví dụ: gõ ni3 là tự ra nǐ nhé; thanh 1=1, thanh 2=2, thanh 3=3, thanh 4=4).
- Không dùng ký hiệu markdown phức tạp (** hoặc #) hoặc emoji."""


@router.post("/hoi-dap")
async def ask_study_ai(body: StudyAskIn, student: dict = Depends(require_student)):
    """Hỏi đáp AI nhận biết chính xác bước & từ đang học; làm ấm sẵn tệp giọng nói để giảm delay."""
    uid = student["ma_nguoi_dung"]
    ctx_dict = body.chi_tiet.model_dump() if body.chi_tiet else {}
    last_q = body.tin_nhan[-1].noi_dung if body.tin_nhan else ""
    step_block = ""
    if ctx_dict:
        pron_tip = _build_pronunciation_context(
            str(ctx_dict.get("pinyin") or ""),
            str(ctx_dict.get("am_boi") or ""),
            str(ctx_dict.get("ghi_chu") or ""),
        )
        step_block = (
            f"\n- Bài học: {ctx_dict.get('bai_ten')}\n"
            f"- Bước hiện tại trên màn hình: {ctx_dict.get('buoc_ten')}\n"
            f"- Từ đang hiển thị: {ctx_dict.get('chu_han')} | Pinyin chuẩn: {ctx_dict.get('pinyin')} "
            f"| Cách gõ chữ+số: {ctx_dict.get('pinyin_so')} | Nghĩa tiếng Việt: {ctx_dict.get('nghia')}\n"
            + (f"- {pron_tip}\n" if pron_tip else "")
            + f"- Câu ví dụ: {ctx_dict.get('vd_cau')} ({ctx_dict.get('vd_pinyin')}) = {ctx_dict.get('vd_nghia')}\n"
        )
    context = f"{body.ngu_canh}{step_block}"
    try:
        reply = await asyncio.to_thread(
            stateless_tutor.ask,
            f"hv:{uid}",
            context,
            [m.model_dump() for m in body.tin_nhan],
            system_prompt=STUDY_COMPANION_SYSTEM_PROMPT,
        )
        _warm_ai_voice_task(reply)
        return {"tra_loi": reply}
    except stateless_tutor.QuotaLimitError as error:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=error.message,
            headers={"Retry-After": str(error.retry_after)},
        )
    except (ValueError, stateless_tutor.AiNotConfiguredError, stateless_tutor.AiProviderError):
        reply = study_service.fallback_study_reply(last_q, ctx_dict)
        _warm_ai_voice_task(reply)
        return {"tra_loi": reply}
