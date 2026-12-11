"""Nhiệm vụ ngày (mục 4.5): 3 nhiệm vụ cố định, mỗi cái +1 năng lượng, nhận 1 lần/ngày (theo ngày của máy chủ).

Tiến độ tính lại từ lượt làm (không lưu riêng); chỉ lưu việc nhận thưởng (nhat_ky_thuong, có chỉ mục duy nhất theo ngày).
Đang 5/5 thì chưa nhận được nhưng giữ quyền nhận đến hết ngày.
"""
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.modules.common.service_errors import ConflictError, NotFoundError, RuleError
from app.modules.practice.services import path_view

MISSIONS = [
    {"ma": "nv_so_tay", "ten": "Ôn 5 câu củng cố điểm yếu", "can": 5, "duong_dan": "/hoc-vien/so-tay-cau-sai", "nut": "Ôn ngay"},
    {"ma": "nv_on_luyen", "ten": "Hoàn thành 1 bài Ôn luyện", "can": 1, "duong_dan": "/hoc-vien/on-luyen", "nut": "Học tiếp"},
    # Giữ mã nhận thưởng cũ để dùng chỉ mục chống nhận trùng theo ngày.
    {"ma": "nv_thi_thu", "ten": "Ôn lại 1 bài đã đạt", "can": 1, "duong_dan": "/hoc-vien/on-luyen", "nut": "Ôn lại"},
]


def _progress(db: Session, uid: int) -> dict:
    p = {"u": uid}
    so_tay = db.execute(text("""
        SELECT COUNT(DISTINCT q.ma_goc_id) FROM cau_tra_loi a
        JOIN luot_lam l ON l.id = a.luot_lam_id JOIN cau_hoi q ON q.id = a.cau_hoi_id
        WHERE l.nguoi_dung_id = :u AND l.loai_boc_cau = 'so_tay' AND a.xac_nhan_luc >= CURDATE()
          AND a.trang_thai_thao_tac = 'da_tra_loi'"""), p).scalar_one()  # câu Bỏ qua không tính là đã ôn
    on_luyen = db.execute(text("""
        SELECT COUNT(*) FROM luot_lam l LEFT JOIN noi_dung_luyen_thi b ON b.id = l.bo_de_id
        WHERE l.nguoi_dung_id = :u AND l.trang_thai = 'da_nop' AND l.nop_luc >= CURDATE()
          AND (
            b.loai IN ('bai', 'cuoi_chu_de')
            OR (l.loai_boc_cau IN ('vuot_chu_de', 'bat_dau_cap', 'vuot_chang') AND l.ap_dung_luc IS NOT NULL)
          )
          AND EXISTS(SELECT 1 FROM cau_tra_loi a WHERE a.luot_lam_id = l.id AND a.trang_thai_thao_tac = 'da_tra_loi')"""),
        p).scalar_one()
    on_lai = db.execute(text("""
        SELECT COUNT(*) FROM luot_lam l JOIN noi_dung_luyen_thi b ON b.id = l.bo_de_id
        JOIN nhat_ky_nang_luong_kinh_nghiem n ON n.nguoi_dung_id = l.nguoi_dung_id AND n.bo_de_goc_id = b.ma_goc_id
          AND n.ly_do IN ('kn_bai', 'kn_cuoi_chu_de') AND n.luot_lam_id < l.id AND n.tao_luc <= l.bat_dau_luc
        WHERE l.nguoi_dung_id = :u AND l.muc_dich = 'on_lai' AND l.trang_thai = 'da_nop' AND l.nop_luc >= CURDATE()
          AND b.loai IN ('bai', 'cuoi_chu_de')
          AND EXISTS(SELECT 1 FROM cau_tra_loi a WHERE a.luot_lam_id = l.id
                     AND a.trang_thai_thao_tac = 'da_tra_loi')"""), p).scalar_one()
    return {"nv_so_tay": int(so_tay), "nv_on_luyen": int(on_luyen), "nv_thi_thu": int(on_lai)}


def _review_lesson(db: Session, uid: int) -> int | None:
    return db.execute(text("""
        SELECT b.ma_goc_id FROM nhat_ky_nang_luong_kinh_nghiem n
        JOIN noi_dung_luyen_thi b ON b.ma_goc_id = n.bo_de_goc_id AND b.trang_thai = 'da_dang'
        JOIN noi_dung_luyen_thi t ON t.ma_goc_id = b.chu_de_id AND t.loai = 'chu_de' AND t.loai_chu_de = 'chinh' AND t.trang_thai = 'da_dang'
        WHERE n.nguoi_dung_id = :u AND n.ly_do IN ('kn_bai', 'kn_cuoi_chu_de')
          AND b.loai IN ('bai', 'cuoi_chu_de')
          AND EXISTS(SELECT 1 FROM noi_dung_luyen_thi_cau_hoi i WHERE i.bo_de_id = b.id)
        ORDER BY n.id DESC LIMIT 1"""), {"u": uid}).scalar_one_or_none()


def _reviewable(db: Session, uid: int) -> int:
    """Số câu bổ trợ và Sổ tay có thể ôn ngay."""
    from app.modules.mistake_notebook.services.notebook_service import reviewable_count  # tránh import vòng
    return reviewable_count(db, uid)


def _effective_target(m: dict, notebook_count: int, done_raw: int) -> tuple[int, str]:
    if m["ma"] == "nv_so_tay":
        if max(notebook_count, done_raw) == 0:
            return 0, m["ten"]  # Sổ tay không còn câu cần ôn: nhiệm vụ không áp dụng hôm nay (ẩn đi, không chặn ai)
        if max(notebook_count, done_raw) < m["can"]:
            target = max(notebook_count, done_raw)
            return target, f"Ôn {target} câu củng cố điểm yếu"
    return m["can"], m["ten"]


def list_missions(db: Session, uid: int) -> dict:
    from app.modules.mistake_notebook.services.notebook_service import RECOVERY_DAILY_LIMIT, recoveries_today

    energy, max_energy = path_view.sync_user_energy(db, uid, auto_commit=True)
    progress = _progress(db, uid)
    claimed = {r[0] for r in db.execute(text("""
        SELECT ly_do FROM nhat_ky_nang_luong_kinh_nghiem WHERE nguoi_dung_id = :u AND tao_luc >= CURDATE()
          AND ly_do IN ('nv_so_tay', 'nv_on_luyen', 'nv_thi_thu')"""), {"u": uid}).all()}
    notebook = _reviewable(db, uid)
    items = []
    for m in MISSIONS:
        ma = m["ma"]
        can_eff, ten_eff = _effective_target(m, notebook, progress[ma])
        if can_eff == 0 and ma not in claimed:
            continue  # không áp dụng hôm nay: ẩn khỏi danh sách
        done = min(progress[ma], can_eff)
        item = {**m, "ten": ten_eff, "can": can_eff, "da_lam": done, "xong": done >= can_eff, "da_nhan": ma in claimed,
                "ghi_chu": "Sổ tay câu sai chưa có câu cần ôn (câu làm sai khi học sẽ tự lưu vào đây)" if ma == "nv_so_tay" and notebook == 0 and done == 0 else None}
        if ma == "nv_thi_thu" and not item["xong"] and not item["da_nhan"]:
            lesson = _review_lesson(db, uid)
            if lesson is None:
                continue
            item["bai_ma_goc_id"] = lesson
        items.append(item)
    return {
        "nang_luong": energy, "nang_luong_toi_da": max_energy, "nhiem_vu": items,
        "hoi_nang_luong": {"da_dung": recoveries_today(db, uid), "toi_da": RECOVERY_DAILY_LIMIT},
    }


def claim(db: Session, uid: int, ma: str) -> dict:
    mission = next((m for m in MISSIONS if m["ma"] == ma), None)
    if mission is None:
        raise NotFoundError()
    try:
        db.execute(text("SELECT id FROM nguoi_dung WHERE id = :u FOR UPDATE"), {"u": uid})
        energy, max_energy = path_view.sync_user_energy(db, uid, auto_commit=False)
        notebook = _reviewable(db, uid)
        prog = _progress(db, uid)
        can_eff, _ = _effective_target(mission, notebook, prog[ma])
        if can_eff == 0:
            raise RuleError("Hôm nay nhiệm vụ này chưa áp dụng (Sổ tay câu sai không có câu cần ôn)")
        if prog[ma] < can_eff:
            raise RuleError("Chưa hoàn thành nhiệm vụ")
        if db.execute(text("SELECT 1 FROM nhat_ky_nang_luong_kinh_nghiem WHERE nguoi_dung_id = :u AND ly_do = :l AND tao_luc >= CURDATE()"),
                      {"u": uid, "l": ma}).first():
            raise ConflictError("Hôm nay đã nhận thưởng nhiệm vụ này")
        if energy >= max_energy:
            raise RuleError(f"Năng lượng đang đầy {max_energy}/{max_energy}. Quyền nhận giữ đến hết hôm nay")
        db.execute(text("UPDATE nguoi_dung SET nang_luong = nang_luong + 1 WHERE id = :u"), {"u": uid})
        db.execute(text("INSERT INTO nhat_ky_nang_luong_kinh_nghiem (nguoi_dung_id, ly_do, so_luong) VALUES (:u, :l, 1)"), {"u": uid, "l": ma})
        db.commit()
    except IntegrityError as error:
        db.rollback()
        if getattr(getattr(error, "orig", None), "args", [None])[0] == 1062:
            raise ConflictError("Hôm nay đã nhận thưởng nhiệm vụ này") from error
        raise
    except Exception:
        db.rollback()
        raise
    return {"message": "+1 năng lượng", "nang_luong": energy + 1, "nang_luong_toi_da": max_energy}
