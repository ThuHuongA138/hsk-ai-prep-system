"""Kiểm tra trùng lặp nội dung khi soạn câu."""
import re
import unicodedata
from difflib import SequenceMatcher

from sqlalchemy import text
from sqlalchemy.orm import Session

SIMILAR_RATIO = 0.85  # ngưỡng coi là gần trùng


# ---------------------------------------------------------------- kiểm tra trùng lặp

def _normalize(value: str | None) -> str:
    value = unicodedata.normalize("NFKC", value or "").lower()
    value = re.sub(r"_+|（\s*）|\(\s*\)", "", value)
    return re.sub(r"[\s\W]+", "", value)


def find_similar(db: Session, items: list[dict], limit: int = 3) -> list[list[dict]]:
    """Với mỗi câu (noi_dung, cap_do_id, dang), tìm câu đã có cùng cấp và dạng có nội dung gần trùng."""
    levels = {(int(i["cap_do_id"]), i["dang"]) for i in items if i.get("cap_do_id") and i.get("dang")}
    bank: dict[tuple[int, str], list[dict]] = {}
    for cap, dang in levels:
        rows = db.execute(text("""
            SELECT q.id, q.ma_goc_id, q.trang_thai, q.noi_dung
            FROM cau_hoi q LEFT JOIN cau_hoi p ON p.id = q.cau_cha_id
            WHERE q.dang = :d AND COALESCE(q.cap_do_id, p.cap_do_id) = :c AND q.trang_thai IN ('nhap', 'da_dang')
              AND q.noi_dung IS NOT NULL
        """), {"d": dang, "c": cap}).mappings().all()
        bank[(cap, dang)] = [dict(r, chuan=_normalize(r["noi_dung"])) for r in rows]
    db.rollback()
    result = []
    for item in items:
        target = _normalize(item.get("noi_dung"))
        found = []
        if len(target) >= 4:
            for row in bank.get((int(item.get("cap_do_id") or 0), item.get("dang")), []):
                if item.get("bo_qua_ma_goc") and row["ma_goc_id"] == item["bo_qua_ma_goc"]:
                    continue
                ratio = 1.0 if row["chuan"] == target else SequenceMatcher(None, target, row["chuan"]).ratio()
                if ratio >= SIMILAR_RATIO:
                    found.append({"id": row["id"], "ma_goc_id": row["ma_goc_id"], "trang_thai": row["trang_thai"],
                                  "noi_dung": (row["noi_dung"] or "")[:120], "do_giong": round(ratio, 2)})
        found.sort(key=lambda x: -x["do_giong"])
        result.append(found[:limit])
    return result
