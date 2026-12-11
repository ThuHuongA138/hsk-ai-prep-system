"""Thông số bài ôn tổng hợp trước Thi thử."""

from sqlalchemy import text

SOURCE = "Ôn tổng hợp HSK 3.0"
MINUTES = {
    1: {"nghe": 4, "doc": 6},
    2: {"nghe": 4, "doc": 6, "viet": 5},
    3: {"nghe": 5, "doc": 7, "viet": 8},
    4: {"nghe": 5, "doc": 8, "viet": 12},
}
PASS_PER_SKILL = 60


def status(db, uid, level):
    params = {"u": uid, "c": level["id"], "source": SOURCE}
    rows = db.execute(text("""
        SELECT l.id, COALESCE(q.ky_nang,p.ky_nang) AS skill, COUNT(*) AS total, COUNT(v.diem) AS marked,
               ROUND(100 * SUM(CASE WHEN q.dang IN ('viet_mo','dich_cau')
                      THEN LEAST(1.0,v.diem / GREATEST(1.0,q.diem_toi_da))
                      ELSE v.diem END) / COUNT(*), 2) AS points
        FROM luot_lam l JOIN noi_dung_luyen_thi b ON b.id=l.bo_de_id
        JOIN cau_tra_loi a ON a.luot_lam_id=l.id JOIN cau_hoi q ON q.id=a.cau_hoi_id
        LEFT JOIN cau_hoi p ON p.id=q.cau_cha_id
        LEFT JOIN v_ket_qua_hien_hanh v ON v.cau_tra_loi_id=a.id
        WHERE l.nguoi_dung_id=:u AND l.trang_thai='da_nop' AND b.nguon=:source
          AND b.loai='de_thi' AND b.cap_do_id=:c
        GROUP BY l.id,skill ORDER BY l.id DESC
    """), params).mappings().all()
    attempts = {}
    for row in rows:
        attempts.setdefault(row["id"], {})[row["skill"]] = row
    required = MINUTES.get(int(level["thu_tu"]), {})
    passed = any(set(skills) == set(required) and all(
        r["marked"] == r["total"] and r["points"] >= PASS_PER_SKILL for r in skills.values()
    ) for skills in attempts.values())
    latest = next(iter(attempts), None)
    pending = bool(latest and any(r["marked"] != r["total"] for r in attempts[latest].values()))
    return {"dat": passed, "cho_cham": pending, "luot_gan_nhat": latest}
