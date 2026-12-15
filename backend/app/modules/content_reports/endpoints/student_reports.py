"""Học viên báo lỗi nội dung câu hỏi (đề sai, đáp án sai, âm thanh/hình lỗi...), xin phúc khảo điểm câu Viết
do AI chấm (bao_loi.loai = 'cham_sai') và xem phản hồi của Giảng viên.

Quy tắc:
- Chỉ gửi yêu cầu cho câu trong lượt Thi thử đã nộp của chính mình.
- Mỗi loại phản ánh chỉ có một yêu cầu đang mở cho mỗi câu trả lời.
- Mỗi tài khoản gửi tối đa 5 yêu cầu báo lỗi hoặc phúc khảo mỗi ngày.
- Báo lỗi đổ về trang "Báo lỗi nội dung" của Giảng viên; kết luận và phản hồi hiện lại cho học viên.
"""
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, ConfigDict, Field, field_validator
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.database.integrity import is_duplicate_key
from app.database.session import get_db
from app.modules.common.service_errors import ConflictError, NotFoundError, RuleError, run_service
from app.modules.mock_tests.services.readiness import SOURCE as PREPARATION_SOURCE
from app.modules.questions.schemas.question_payload import _clean_text
from app.security.require_student import require_student

router = APIRouter(prefix="/bao-loi")

KIND_VI = {
    "de_sai": "Đề bài sai hoặc khó hiểu",
    "dap_an_sai": "Đáp án sai",
    "nhieu_dap_an": "Có nhiều hơn một đáp án đúng",
    "am_thanh": "Âm thanh lỗi hoặc không khớp",
    "hinh_anh": "Hình ảnh lỗi",
    "giai_thich": "Giải thích chưa đúng",
    "khac": "Lỗi khác",
    "cham_sai_viet": "Xin phúc khảo điểm bài Viết",
}
WRITING_TYPES = ("viet_mo", "dich_cau")
DAILY_REPORT_LIMIT = 5


class ReportIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    luot_lam_id: int = Field(..., ge=1)
    cau_hoi_id: int = Field(..., ge=1)
    loai_loi: Literal["de_sai", "dap_an_sai", "nhieu_dap_an", "am_thanh", "hinh_anh", "giai_thich", "khac", "cham_sai_viet"]
    mo_ta: str = Field(..., min_length=5, max_length=1000)

    @field_validator("mo_ta", mode="before")
    @classmethod
    def _strip(cls, value):
        return _clean_text(value) or ""


@router.post("")
def post_report(body: ReportIn, db: Session = Depends(get_db), student: dict = Depends(require_student)):
    uid = student["ma_nguoi_dung"]

    def action():
        # Kết thúc giao dịch đọc của bước xác thực. Khóa tài khoản trước khi đọc
        # hạn mức để các yêu cầu đồng thời đều thấy những lượt vừa được lưu.
        db.rollback()
        db.execute(text("SELECT id FROM nguoi_dung WHERE id = :u FOR UPDATE"), {"u": uid})
        row = db.execute(text("""
            SELECT a.id, l.trang_thai, l.nguoi_dung_id, q.dang, b.loai, b.nguon
            FROM cau_tra_loi a JOIN luot_lam l ON l.id = a.luot_lam_id JOIN cau_hoi q ON q.id = a.cau_hoi_id
            LEFT JOIN noi_dung_luyen_thi b ON b.id = l.bo_de_id
            WHERE a.luot_lam_id = :l AND a.cau_hoi_id = :q
        """), {"l": body.luot_lam_id, "q": body.cau_hoi_id}).mappings().first()
        if row is None or row["nguoi_dung_id"] != uid:
            raise NotFoundError()
        if row["loai"] != "de_thi" or row["nguon"] == PREPARATION_SOURCE or row["trang_thai"] != "da_nop":
            raise RuleError("Chỉ gửi báo lỗi hoặc phúc khảo sau khi đã nộp bài Thi thử.")
        regrade = body.loai_loi == "cham_sai_viet"
        graded_round = None
        if regrade:
            # Phúc khảo chỉ áp dụng câu Viết mở / Dịch câu đã có kết quả chấm (AI hoặc Giảng viên)
            if row["dang"] not in WRITING_TYPES:
                raise RuleError("Chỉ xin phúc khảo được câu Viết hoặc Dịch câu")
            graded_round = db.execute(
                text("SELECT MAX(lan) FROM ket_qua_cham_cau_tra_loi WHERE cau_tra_loi_id = :a AND trang_thai = 'hoan_tat'"),
                {"a": row["id"]},
            ).scalar()
            if graded_round is None:
                raise RuleError("Câu này chưa có kết quả chấm để phúc khảo")
        today_count = db.execute(text("""
            SELECT COUNT(*)
            FROM bao_loi_va_phuc_khao b
            JOIN cau_tra_loi a ON a.id = b.cau_tra_loi_id
            JOIN luot_lam l ON l.id = a.luot_lam_id
            JOIN noi_dung_luyen_thi d ON d.id = l.bo_de_id
            WHERE l.nguoi_dung_id = :u
              AND d.loai = 'de_thi' AND COALESCE(d.nguon, '') <> :prep_source
              AND b.tao_luc >= CURDATE()
        """), {"u": uid, "prep_source": PREPARATION_SOURCE}).scalar_one()
        if today_count >= DAILY_REPORT_LIMIT:
            db.rollback()
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail=f"Bạn đã đạt giới hạn {DAILY_REPORT_LIMIT} yêu cầu báo lỗi hoặc phúc khảo hôm nay. "
                       "Vui lòng thử lại vào ngày mai.",
            )
        try:
            if regrade:
                db.execute(
                    text("INSERT INTO bao_loi_va_phuc_khao (cau_tra_loi_id, loai, ly_do, lan_bi_bao) VALUES (:a, 'cham_sai', :r, :lan)"),
                    {"a": row["id"], "r": body.mo_ta, "lan": int(graded_round)},
                )
            else:
                db.execute(
                    text("INSERT INTO bao_loi_va_phuc_khao (cau_tra_loi_id, loai, ly_do) VALUES (:a, 'noi_dung', :r)"),
                    {"a": row["id"], "r": f"[{KIND_VI[body.loai_loi]}] {body.mo_ta}"},
                )
            db.commit()
        except IntegrityError as error:
            db.rollback()
            if is_duplicate_key(error, "uq_bao_loi_dang_mo"):
                raise ConflictError("Bạn đã gửi phản ánh cho câu này, Giảng viên đang xem xét") from error
            raise
    run_service(action, "Không tìm thấy câu trong lượt làm của bạn")
    return {"message": "Đã gửi yêu cầu. Giảng viên sẽ xem xét và phản hồi."}


@router.get("/cua-toi")
def my_reports(so_dong: int = Query(20, ge=1, le=50), db: Session = Depends(get_db),
               student: dict = Depends(require_student)):
    rows = db.execute(text("""
        SELECT b.id, b.loai, b.ly_do, b.tao_luc, b.nhan_luc, b.xu_ly_luc, b.ket_luan, b.phan_hoi,
               LEFT(COALESCE(q.noi_dung, p.noi_dung, ''), 120) AS noi_dung_cau
        FROM bao_loi_va_phuc_khao b
        JOIN cau_tra_loi a ON a.id = b.cau_tra_loi_id
        JOIN luot_lam l ON l.id = a.luot_lam_id
        JOIN cau_hoi q ON q.id = a.cau_hoi_id
        LEFT JOIN cau_hoi p ON p.id = q.cau_cha_id
        WHERE l.nguoi_dung_id = :u
        ORDER BY b.tao_luc DESC LIMIT :n
    """), {"u": student["ma_nguoi_dung"], "n": so_dong}).mappings().all()
    return {"muc": [dict(r) for r in rows]}
