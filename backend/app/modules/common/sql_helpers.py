from sqlalchemy import text


def delete_draft_root_row(db, row: dict, do_delete) -> None:
    """Xóa dòng gốc của bản nháp phiên bản đầu (ma_goc_id trỏ chính nó).
    FK tự tham chiếu (fk_cau_hoi_goc / fk_bo_de_goc) chặn lệnh DELETE (lỗi 1451),
    nên tắt kiểm tra FK trong phiên rồi bật lại ngay sau khi xóa."""
    if row["ma_goc_id"] == row["id"]:
        db.execute(text("SET FOREIGN_KEY_CHECKS = 0"))
        try:
            do_delete()
        finally:
            db.execute(text("SET FOREIGN_KEY_CHECKS = 1"))
    else:
        do_delete()


def in_params(prefix: str, values) -> tuple[str, dict]:
    """Tạo ':p0, :p1' và dict tham số cho câu IN (...)."""
    params = {f"{prefix}{n}": v for n, v in enumerate(values)}
    return ", ".join(f":{k}" for k in params) or "NULL", params
