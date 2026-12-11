"""Sổ tay câu sai & lượt ôn Sổ tay (mục 5.3).

- Chỉ câu thuộc bài Ôn luyện/cuối chủ đề (câu đề Thi thử, kể cả câu hình và câu nghe, không vào); câu sai Thi thử xem lại trong Lịch sử thi.
- Danh sách: nội dung, pinyin/nghĩa, kỹ năng, đáp án, số lần sai, ngày cần ôn, nguồn gần nhất (suy ra từ lượt làm, không lưu thêm).
- Lượt ôn tối đa 5 câu: ưu tiên câu mới cùng nhóm hay sai, sau đó dùng câu Sổ tay; không cần năng lượng.
- Trạng thái: Cần ôn →(đúng)→ Chờ ôn lại (hẹn hôm sau) →(đúng khi đến hạn)→ Đã củng cố (+1 KN lần đầu).
  Sai ở bất kỳ trạng thái nào → Cần ôn. Ôn sớm đúng không nâng Chờ ôn lại lên Đã củng cố.
- Câu đã trả lời trong lượt ôn được đếm cho nhiệm vụ "Ôn 5 câu củng cố điểm yếu".
"""
import random

from sqlalchemy import text
from sqlalchemy.orm import Session

from app.modules.common.service_errors import ConflictError, NotFoundError, RuleError
from app.modules.common.sql_helpers import in_params
from app.modules.grading import (
    CHOICE_TYPES,
    correct_option_id,
    is_correct as _is_correct,
    load_questions_by_ids as _load_questions,
    displayed_choice_labels,
    shuffle_choice_options as _options_of,
    student_stem,
)
from app.modules.mistake_notebook.services import missions
from app.modules.practice.services import path_view

REVIEW_SIZE = 5
RECOVERY_MIN_RATIO = 0.8
RECOVERY_DAILY_LIMIT = 3  # Tối đa số lần hồi +1 năng lượng từ Sổ tay mỗi ngày (chống ôn lặp để cày năng lượng)
GRADABLE = "('chon_mot', 'dung_sai', 'chon_bo_chung', 'sap_xep', 'dien_chu')"
SOURCE_SQL = """(SELECT COALESCE(b.ten, CASE l.loai_boc_cau WHEN 'vuot_chu_de' THEN 'Kiểm tra vượt chủ đề' WHEN 'so_tay' THEN 'Ôn Sổ tay câu sai'
                                       WHEN 'on_ho_tro' THEN 'Ôn củng cố điểm yếu'
                                       ELSE 'Bài kiểm tra' END)
                 FROM cau_tra_loi a JOIN cau_hoi x ON x.id = a.cau_hoi_id JOIN luot_lam l ON l.id = a.luot_lam_id
                 JOIN v_ket_qua_hien_hanh v ON v.cau_tra_loi_id = a.id LEFT JOIN noi_dung_luyen_thi b ON b.id = l.bo_de_id
                 WHERE l.nguoi_dung_id = s.nguoi_dung_id AND x.ma_goc_id = s.cau_hoi_goc_id AND v.diem < 1
                 ORDER BY a.id DESC LIMIT 1)"""
WRONG_SQL = """(SELECT COUNT(DISTINCT a.luot_lam_id) FROM cau_tra_loi a JOIN cau_hoi x ON x.id = a.cau_hoi_id
                 JOIN luot_lam l ON l.id = a.luot_lam_id JOIN v_ket_qua_hien_hanh v ON v.cau_tra_loi_id = a.id
                 WHERE l.nguoi_dung_id = s.nguoi_dung_id AND x.ma_goc_id = s.cau_hoi_goc_id AND v.diem < 1)"""
# Sổ tay chỉ gồm câu nằm trong bài Ôn luyện/cuối chủ đề (câu đề Thi thử dùng chung âm thanh/hình nên xem lại ở Lịch sử thi)
# và chấm tự động được (dòng Viết/Dịch cũ còn trong CSDL không ôn được nên ẩn, không đếm là "Cần ôn"/"đến hạn")
PRACTICE_ONLY = f"""EXISTS(SELECT 1 FROM noi_dung_luyen_thi_cau_hoi i JOIN noi_dung_luyen_thi b ON b.id = i.bo_de_id JOIN cau_hoi v ON v.id = i.cau_hoi_id
                          WHERE v.ma_goc_id = s.cau_hoi_goc_id AND b.loai IN ('bai', 'cuoi_chu_de') AND v.dang IN {GRADABLE})"""
def _assisted_sql(root: str, before: str) -> str:
    """Câu gốc đã được hỗ trợ trong ngày trước thời điểm `before`: xem lời giải hoặc Xiang trả lời (mục 2.1, kiểu Khan Academy).
    Hỗ trợ SAU khi đã tự trả lời không làm mất "tự làm đúng"."""
    return f"""EXISTS(
            SELECT 1 FROM cau_tra_loi x
            JOIN cau_hoi c ON c.id = x.cau_hoi_id
            JOIN luot_lam lx ON lx.id = x.luot_lam_id
            WHERE lx.nguoi_dung_id = :u AND c.ma_goc_id = {root}
              AND ((x.xem_loi_giai_luc >= CURDATE() AND x.xem_loi_giai_luc < {before})
                   OR EXISTS(SELECT 1 FROM tin_nhan_hoi_xiang t
                             WHERE t.cau_tra_loi_id = x.id AND t.vai = 'xiang'
                               AND t.tao_luc >= CURDATE() AND t.tao_luc < {before})))"""


# Câu đưa được vào lượt ôn (start_review) và cũng là chỉ tiêu nhiệm vụ "Ôn N câu" (missions)
REVIEWABLE_FROM = f"""
            FROM so_tay_cau_sai s
            JOIN cau_hoi p ON p.id = (SELECT x.id FROM cau_hoi x WHERE x.ma_goc_id = s.cau_hoi_goc_id AND x.trang_thai = 'da_dang'
                                      ORDER BY x.phien_ban DESC LIMIT 1)
            WHERE s.nguoi_dung_id = :u AND s.trang_thai IN ('can_on', 'cho_on_lai') AND p.dang IN {GRADABLE}
              AND {PRACTICE_ONLY}
              -- Câu đã xem lời giải / hỏi Xiang hôm nay: làm đúng hôm nay cũng không được tính, nên không đưa vào
              -- lượt ôn trong ngày (ôn đi ôn lại vô ích); từ ngày mai câu tự quay lại
              AND NOT {_assisted_sql('s.cau_hoi_goc_id', 'NOW()')}"""


def self_correct_count(db: Session, uid: int, luot_id: int) -> int:
    """Số câu tự làm đúng trong lượt ôn: cùng quy tắc với nâng củng cố; xem lời giải / hỏi Xiang SAU khi trả lời không bị trừ."""
    return int(db.execute(text(f"""
        SELECT COUNT(*) FROM cau_tra_loi a
        JOIN cau_hoi q ON q.id = a.cau_hoi_id
        JOIN v_ket_qua_hien_hanh v ON v.cau_tra_loi_id = a.id
        WHERE a.luot_lam_id = :l AND v.diem >= 1 AND COALESCE(a.muc_goi_y, 0) = 0
          AND NOT {_assisted_sql('q.ma_goc_id', 'a.xac_nhan_luc')}"""), {"u": uid, "l": luot_id}).scalar_one())


def reviewable_count(db: Session, uid: int) -> int:
    notebook_count = int(db.execute(text(f"SELECT COUNT(*) {REVIEWABLE_FROM}"), {"u": uid}).scalar_one())
    return notebook_count + len(_supplemental_review_questions(db, uid))


WEAK_GROUPS_SQL = f"""
    SELECT COALESCE(p.cap_do_id, cha.cap_do_id) AS cap_do_id, COALESCE(p.ky_nang, cha.ky_nang) AS ky_nang,
           p.nhom_kien_thuc_id, SUM(GREATEST(1, {WRONG_SQL})) AS so_lan_sai
    FROM so_tay_cau_sai s
    JOIN cau_hoi p ON p.id = (SELECT x.id FROM cau_hoi x WHERE x.ma_goc_id = s.cau_hoi_goc_id
                              AND x.trang_thai = 'da_dang' ORDER BY x.phien_ban DESC LIMIT 1)
    LEFT JOIN cau_hoi cha ON cha.id = p.cau_cha_id
    WHERE s.nguoi_dung_id = :u AND s.trang_thai IN ('can_on', 'cho_on_lai')
      AND p.nhom_kien_thuc_id IS NOT NULL AND {PRACTICE_ONLY}
    GROUP BY COALESCE(p.cap_do_id, cha.cap_do_id), COALESCE(p.ky_nang, cha.ky_nang), p.nhom_kien_thuc_id
"""


def _supplemental_review_questions(db: Session, uid: int) -> list[int]:
    return list(db.execute(text(f"""
        WITH diem_yeu AS ({WEAK_GROUPS_SQL}), kho AS (
            SELECT DISTINCT p.id, p.ma_goc_id, t.cap_do_id, t.ky_nang, p.nhom_kien_thuc_id
            {path_view.SUPPLEMENTAL_QUESTIONS_FROM}
        )
        SELECT k.id FROM kho k JOIN diem_yeu d
          ON d.cap_do_id = k.cap_do_id AND d.ky_nang = k.ky_nang AND d.nhom_kien_thuc_id = k.nhom_kien_thuc_id
        WHERE NOT EXISTS(SELECT 1 FROM so_tay_cau_sai s WHERE s.nguoi_dung_id = :u AND s.cau_hoi_goc_id = k.ma_goc_id)
          AND NOT EXISTS (
              SELECT 1 FROM cau_tra_loi a JOIN luot_lam l ON l.id = a.luot_lam_id JOIN cau_hoi q ON q.id = a.cau_hoi_id
              WHERE l.nguoi_dung_id = :u AND q.ma_goc_id = k.ma_goc_id
                AND NOT (COALESCE(l.loai_boc_cau, '') = 'so_tay' AND l.trang_thai = 'dang_lam'
                         AND l.bat_dau_luc >= CURDATE() AND a.xac_nhan_luc IS NULL)
          )
        ORDER BY d.so_lan_sai DESC, k.id
        LIMIT {REVIEW_SIZE}"""), {"u": uid}).scalars().all())


def _recovery_questions(db: Session, uid: int) -> tuple[list[int], int | None, str | None]:
    current_level = path_view.current_proficiency(db, uid)
    rows = db.execute(text(f"""
        WITH kho AS (
            SELECT DISTINCT p.id, p.ma_goc_id, p.nhom_kien_thuc_id, t.cap_do_id, t.ky_nang, 1 AS bo_tro
            {path_view.SUPPLEMENTAL_QUESTIONS_FROM}
            UNION ALL
            SELECT DISTINCT p.id, p.ma_goc_id, p.nhom_kien_thuc_id, t.cap_do_id, t.ky_nang, 0 AS bo_tro
            FROM noi_dung_luyen_thi t
            JOIN noi_dung_luyen_thi b ON b.chu_de_id = t.ma_goc_id AND b.trang_thai = 'da_dang' AND b.loai IN ('bai', 'cuoi_chu_de')
            JOIN noi_dung_luyen_thi_cau_hoi i ON i.bo_de_id = b.id AND NOT i.la_cau_vi_du
            JOIN cau_hoi q ON q.id = i.cau_hoi_id
            JOIN cau_hoi p ON p.id = (SELECT x.id FROM cau_hoi x WHERE x.ma_goc_id = q.ma_goc_id AND x.trang_thai = 'da_dang'
                                      ORDER BY x.phien_ban DESC LIMIT 1)
            WHERE t.loai = 'chu_de' AND t.loai_chu_de = 'chinh' AND t.trang_thai = 'da_dang' AND p.dang IN {GRADABLE}
        ), diem_yeu AS ({WEAK_GROUPS_SQL}), da_gap AS (
            SELECT q.ma_goc_id, MAX(l.bat_dau_luc) AS lan_cuoi
            FROM luot_lam l JOIN cau_tra_loi a ON a.luot_lam_id = l.id JOIN cau_hoi q ON q.id = a.cau_hoi_id
            WHERE l.nguoi_dung_id = :u
            GROUP BY q.ma_goc_id
        ), xep_hang AS (
            SELECT k.id, k.cap_do_id, k.ky_nang, c.thu_tu, k.bo_tro, d.so_lan_sai, g.lan_cuoi,
                   ROW_NUMBER() OVER (PARTITION BY k.cap_do_id, k.ky_nang
                       ORDER BY (g.lan_cuoi IS NULL AND k.bo_tro = 1 AND d.so_lan_sai IS NOT NULL) DESC,
                                (g.lan_cuoi IS NULL) DESC, k.bo_tro DESC, d.so_lan_sai DESC, g.lan_cuoi, k.id) AS hang,
                   COUNT(*) OVER (PARTITION BY k.cap_do_id, k.ky_nang) AS so_cau
            FROM kho k JOIN cap_do c ON c.id = k.cap_do_id
            LEFT JOIN diem_yeu d ON d.cap_do_id = k.cap_do_id AND d.ky_nang = k.ky_nang
                                AND d.nhom_kien_thuc_id = k.nhom_kien_thuc_id
            LEFT JOIN da_gap g ON g.ma_goc_id = k.ma_goc_id
            WHERE c.trang_thai = 'da_dang' AND c.thu_tu <= :cap AND (c.thu_tu >= 2 OR k.ky_nang <> 'viet')
              AND NOT {_assisted_sql('k.ma_goc_id', 'NOW()')}
        ), pham_vi AS (
            SELECT cap_do_id, ky_nang FROM xep_hang WHERE hang = 1 AND so_cau >= {REVIEW_SIZE}
            ORDER BY (lan_cuoi IS NULL AND bo_tro = 1 AND so_lan_sai IS NOT NULL) DESC,
                     thu_tu DESC, (lan_cuoi IS NULL AND bo_tro = 1) DESC, so_lan_sai DESC, cap_do_id, ky_nang
            LIMIT 1
        )
        SELECT x.id, x.cap_do_id, x.ky_nang FROM xep_hang x JOIN pham_vi p
          ON x.cap_do_id = p.cap_do_id AND x.ky_nang = p.ky_nang
        WHERE x.hang <= {REVIEW_SIZE} ORDER BY x.hang
        """), {"u": uid, "cap": current_level["thu_tu"] if current_level else 1}).all()
    if not rows:
        return [], None, None
    return [int(row.id) for row in rows], int(rows[0].cap_do_id), rows[0].ky_nang


# bản đang đăng của câu gốc (nếu có), không thì bản gốc
CURRENT_SQL = """COALESCE((SELECT p.id FROM cau_hoi p WHERE p.ma_goc_id = s.cau_hoi_goc_id AND p.trang_thai = 'da_dang'
                           ORDER BY p.phien_ban DESC LIMIT 1), s.cau_hoi_goc_id)"""


def _answer_text(q: dict, options: dict) -> str | None:
    if q["dang"] in CHOICE_TYPES:
        right = correct_option_id(q, options)
        owner = q["cau_cha_id"] if q["dang"] == "chon_bo_chung" else q["id"]
        o = next((x for x in options[owner]["lua_chon"] if x["id"] == right), None)
        return (o["noi_dung"] or "(hình)") if o else None
    return " / ".join(o["noi_dung"] for o in options[q["id"]]["chap_nhan"]) or None


def list_notebook(db: Session, uid: int, trang_thai: str | None) -> dict:
    counts = {r[0]: int(r[1]) for r in db.execute(text(f"""
        SELECT s.trang_thai, COUNT(*) FROM so_tay_cau_sai s WHERE s.nguoi_dung_id = :u AND s.trang_thai <> 'da_loai' AND {PRACTICE_ONLY}
        GROUP BY s.trang_thai"""), {"u": uid}).all()}
    due = int(db.execute(text(f"""SELECT COUNT(*) FROM so_tay_cau_sai s WHERE s.nguoi_dung_id = :u AND s.trang_thai IN ('can_on', 'cho_on_lai')
                                  AND (s.han_on IS NULL OR s.han_on <= CURDATE()) AND {PRACTICE_ONLY}"""), {"u": uid}).scalar_one())
    where, params = ["s.nguoi_dung_id = :u", "s.trang_thai <> 'da_loai'", PRACTICE_ONLY], {"u": uid}
    if trang_thai:
        where.append("s.trang_thai = :t")
        params["t"] = trang_thai
    rows = db.execute(text(f"""
        SELECT s.cau_hoi_goc_id, s.trang_thai, s.han_on, s.cap_nhat_luc, {CURRENT_SQL} AS cau_hoi_id,
               {WRONG_SQL} AS so_lan_sai, {SOURCE_SQL} AS nguon
        FROM so_tay_cau_sai s WHERE {' AND '.join(where)}
        ORDER BY (s.trang_thai = 'da_cung_co'), (s.han_on IS NULL OR s.han_on <= CURDATE()) DESC, s.cap_nhat_luc DESC
        LIMIT 200"""), params).mappings().all()
    items = []
    if rows:
        questions, options = _load_questions(db, [int(r["cau_hoi_id"]) for r in rows])
        levels = {int(r[0]): r[1] for r in db.execute(text("SELECT id, ten FROM cap_do")).all()}
        for r in rows:
            q = questions[int(r["cau_hoi_id"])]
            parent = questions.get(q["cau_cha_id"]) if q["cau_cha_id"] else None
            # Chưa củng cố thì không lộ đáp án/dịch nghĩa ngay trên danh sách: học viên chép đáp án rồi ôn
            # sẽ "đạt" giả, được hồi năng lượng và được tính củng cố. Đáp án vẫn xem được sau khi Kiểm tra trong lượt ôn.
            consolidated = r["trang_thai"] == "da_cung_co"
            stem = q["noi_dung"] if consolidated else student_stem(q)
            items.append({
                "cau_hoi_goc_id": int(r["cau_hoi_goc_id"]), "trang_thai": r["trang_thai"],
                "han_on": r["han_on"].isoformat() if r["han_on"] else None,
                "so_lan_sai": max(1, int(r["so_lan_sai"] or 0)), "nguon": r["nguon"],
                "noi_dung": stem or (parent and parent["noi_dung"]) or ("(Câu nghe)" if q["tep_audio"] else "(Câu hình)"),
                "pinyin": q["pinyin"], "dich_nghia": q["dich_nghia"] if consolidated else None, "ky_nang": q["ky_nang"],
                "cap_do": levels.get(q["cap_do_id"]), "dap_an": _answer_text(q, options) if consolidated else None,
            })
    return {"dem": {"can_on": counts.get("can_on", 0), "cho_on_lai": counts.get("cho_on_lai", 0),
                    "da_cung_co": counts.get("da_cung_co", 0), "den_han": due}, "cau": items,
            "hoi_nang_luong": {"da_dung": recoveries_today(db, uid), "toi_da": RECOVERY_DAILY_LIMIT}}


def recoveries_today(db: Session, uid: int) -> int:
    """Số lần đã hồi năng lượng từ Sổ tay câu sai trong hôm nay (đọc sổ cái nhat_ky_thuong)."""
    return int(db.execute(
        text("""SELECT COUNT(*) FROM nhat_ky_nang_luong_kinh_nghiem
                WHERE nguoi_dung_id = :u AND ly_do = 'hoi_so_tay' AND tao_luc >= CURDATE()"""),
        {"u": uid},
    ).scalar_one())


def start_review(db: Session, uid: int, mode: str | None = None) -> int:
    kind = "on_ho_tro" if mode == "on_ho_tro" else "so_tay"
    scope = {"u": uid, "kind": kind}
    try:
        db.execute(text("SELECT id FROM nguoi_dung WHERE id = :u FOR UPDATE"), {"u": uid})
        if kind == "on_ho_tro" and recoveries_today(db, uid) >= RECOVERY_DAILY_LIMIT:
            raise RuleError("Hôm nay bạn đã dùng hết lượt hồi năng lượng")
        # lượt ôn mở từ ngày trước: đóng, không mở lại (bộ câu cũ có thể đã lệch với số câu cần ôn hôm nay)
        db.execute(text("""UPDATE luot_lam SET trang_thai = 'da_bo' WHERE nguoi_dung_id = :u AND loai_boc_cau = :kind
                           AND trang_thai = 'dang_lam' AND bat_dau_luc < CURDATE()"""), scope)
        open_id = db.execute(text("""SELECT id FROM luot_lam WHERE nguoi_dung_id = :u AND loai_boc_cau = :kind
                                     AND trang_thai = 'dang_lam' ORDER BY id DESC LIMIT 1"""), scope).scalar_one_or_none()
        if open_id and kind == "on_ho_tro":
            db.commit()
            return int(open_id)
        if open_id:
            # lượt ôn tạo trước khi lọc câu Thi thử: còn câu không thuộc bài Ôn luyện → bỏ lượt đó, tạo lượt mới
            stale = db.execute(text("""
                SELECT 1 FROM cau_tra_loi a JOIN cau_hoi c ON c.id = a.cau_hoi_id
                WHERE a.luot_lam_id = :l AND (NOT EXISTS(
                    SELECT 1 FROM noi_dung_luyen_thi_cau_hoi i JOIN noi_dung_luyen_thi b ON b.id = i.bo_de_id JOIN cau_hoi v ON v.id = i.cau_hoi_id
                    WHERE v.ma_goc_id = COALESCE(c.ma_goc_id, c.id) AND b.loai IN ('bai', 'cuoi_chu_de'))
                OR (:notebook_only AND NOT EXISTS (
                    SELECT 1 FROM so_tay_cau_sai s WHERE s.nguoi_dung_id = :u AND s.cau_hoi_goc_id = c.ma_goc_id)))
                LIMIT 1"""), {"l": open_id, "u": uid, "notebook_only": mode == "so_tay"}).first()
            # lượt tạo khi giới hạn còn lớn hơn REVIEW_SIZE (vd. 10 câu) → bỏ, tạo lượt mới đúng số câu
            oversized = int(db.execute(text("SELECT COUNT(*) FROM cau_tra_loi WHERE luot_lam_id = :l"),
                                       {"l": open_id}).scalar_one()) > REVIEW_SIZE
            if stale is None and not oversized:
                db.commit()
                return int(open_id)
            db.execute(text("UPDATE luot_lam SET trang_thai = 'da_bo' WHERE id = :id"), {"id": open_id})
        cap_do_id = ky_nang = None
        if kind == "on_ho_tro":
            question_ids, cap_do_id, ky_nang = _recovery_questions(db, uid)
            if not question_ids:
                raise RuleError("Chưa có đủ 5 câu đã xuất bản để ôn hồi năng lượng")
            remaining = 0
        else:
            question_ids = _supplemental_review_questions(db, uid) if mode is None else []
            remaining = REVIEW_SIZE - len(question_ids)
            if not question_ids and mode is None:
                done_today = missions._progress(db, uid)["nv_so_tay"]
                if done_today < REVIEW_SIZE:
                    remaining -= done_today
        if remaining:
            question_ids.extend(db.execute(text(f"""
            SELECT p.id {REVIEWABLE_FROM}
            ORDER BY EXISTS(SELECT 1 FROM cau_tra_loi a JOIN luot_lam l ON l.id = a.luot_lam_id JOIN cau_hoi c ON c.id = a.cau_hoi_id
                            WHERE l.nguoi_dung_id = :u AND l.loai_boc_cau = 'so_tay' AND a.xac_nhan_luc >= CURDATE()
                              AND c.ma_goc_id = s.cau_hoi_goc_id) ASC,
                     (s.han_on IS NULL OR s.han_on <= CURDATE()) DESC, {WRONG_SQL} DESC, s.cap_nhat_luc ASC
            LIMIT {remaining}"""), {"u": uid}).scalars().all())
        if not question_ids:
            any_row = db.execute(text(f"SELECT 1 FROM so_tay_cau_sai s WHERE s.nguoi_dung_id = :u AND s.trang_thai <> 'da_loai' AND {PRACTICE_ONLY} LIMIT 1"),
                                 {"u": uid}).first()
            pending_assisted = db.execute(text(f"""SELECT 1 FROM so_tay_cau_sai s WHERE s.nguoi_dung_id = :u
                                                    AND s.trang_thai IN ('can_on', 'cho_on_lai') AND {PRACTICE_ONLY} LIMIT 1"""),
                                          {"u": uid}).first()
            if pending_assisted:
                raise RuleError("Các câu còn cần ôn bạn đã xem lời giải hoặc hỏi Xiang trong hôm nay. "
                                "Làm đúng ngay lúc này chưa được tính củng cố, hãy quay lại ôn từ ngày mai nhé")
            raise RuleError("Không còn câu cần ôn, các câu đều đã củng cố" if any_row
                            else "Sổ tay câu sai trống. Câu làm sai ở Ôn luyện sẽ tự vào đây")
        rng = random.SystemRandom()
        rng.shuffle(question_ids)
        luot_id = int(db.execute(text("""INSERT INTO luot_lam
                (nguoi_dung_id, loai_boc_cau, cap_do_id, ky_nang, trang_thai, vi_tri_hien_tai)
                VALUES (:u, :kind, :cap, :skill, 'dang_lam', 1)"""),
                {**scope, "cap": cap_do_id, "skill": ky_nang}).lastrowid)
        for pos, qid in enumerate(question_ids, start=1):
            db.execute(text("INSERT INTO cau_tra_loi (luot_lam_id, cau_hoi_id, thu_tu, seed_xao) VALUES (:l, :q, :t, :s)"),
                       {"l": luot_id, "q": int(qid), "t": pos, "s": rng.randrange(1, 2**31)})
        db.commit()
        return luot_id
    except Exception:
        db.rollback()
        raise


def _attempt(db: Session, luot_id: int, uid: int, for_update: bool = False) -> dict:
    row = db.execute(text(f"""SELECT id, nguoi_dung_id, trang_thai, loai_boc_cau FROM luot_lam
                              WHERE id = :id AND loai_boc_cau IN ('so_tay', 'on_ho_tro'){' FOR UPDATE' if for_update else ''}"""),
                     {"id": luot_id}).mappings().first()
    if row is None or row["nguoi_dung_id"] != uid:
        raise NotFoundError()
    return dict(row)


def _answers(db: Session, luot_id: int) -> list[dict]:
    return [dict(r) for r in db.execute(text("""
        SELECT a.id, a.cau_hoi_id, a.thu_tu, a.seed_xao, a.trang_thai_thao_tac, a.muc_goi_y,
               a.phuong_an_chon_id, a.van_ban, a.xac_nhan_luc, a.xem_loi_giai_luc, a.phien_ban_luu, v.diem
        FROM cau_tra_loi a LEFT JOIN v_ket_qua_hien_hanh v ON v.cau_tra_loi_id = a.id
        WHERE a.luot_lam_id = :l ORDER BY a.thu_tu"""), {"l": luot_id}).mappings().all()]


def _feedback(q: dict, options: dict, a: dict, state: str | None = None, kn: bool = False,
              not_counted: str | None = None) -> dict:
    is_skipped = a.get("trang_thai_thao_tac") == "bo_qua" or (a["phuong_an_chon_id"] is None and not a["van_ban"])
    if is_skipped:
        return {
            "dung": False,
            "bo_qua": True,
            "dap_an_id": None,
            "dap_an_chap_nhan": [],
            "giai_thich": None,
            "dich_nghia": None,
            "loi_nghe": None,
            "goi_mo": None,
            "trang_thai_moi": state,
            "kn_cung_co": False,
        }
    return {
        "dung": a["diem"] is not None and float(a["diem"]) >= 1,
        "bo_qua": False,
        "dap_an_id": correct_option_id(q, options) if q["dang"] in CHOICE_TYPES else None,
        "dap_an_chap_nhan": [o["noi_dung"] for o in options[q["id"]]["chap_nhan"]],
        "giai_thich": q["giai_thich"],
        "dich_nghia": q["dich_nghia"],
        "loi_nghe": q["loi_nghe"],
        "goi_mo": q.get("goi_y") or "Kiểm tra lại nghĩa từ khóa và ngữ cảnh câu trước khi đối chiếu đáp án.",
        "trang_thai_moi": state,
        "kn_cung_co": kn,  # lượt này có thật sự được +1 KN củng cố cho câu này không
        # Đúng nhưng chưa nâng trạng thái: 'tro_giup' (hôm nay đã xem lời giải / hỏi Xiang / mở gợi ý câu này)
        # hoặc 'on_som' (câu Chờ ôn lại chưa đến hẹn)
        "chua_tinh": not_counted,
    }


def _assisted_reason(db: Session, uid: int, root: int, a: dict) -> str | None:
    """Tải lại lượt ôn: câu làm đúng nhưng đã được trợ giúp trước lúc trả lời thì vẫn hiện lý do chưa tính củng cố."""
    if a["diem"] is None or float(a["diem"]) < 1:
        return None
    if int(a.get("muc_goi_y") or 0) > 0:
        return "tro_giup"
    assisted = db.execute(text(f"SELECT {_assisted_sql(':g', ':t')}"), {"u": uid, "g": root, "t": a["xac_nhan_luc"]}).scalar()
    return "tro_giup" if assisted else None


def get_review(db: Session, luot_id: int, uid: int) -> dict:
    attempt = _attempt(db, luot_id, uid)
    answers = _answers(db, luot_id)
    questions, options = _load_questions(db, [a["cau_hoi_id"] for a in answers])
    roots = [questions[a["cau_hoi_id"]]["ma_goc_id"] for a in answers]
    marks, params = in_params("g", roots)
    states = {int(r[0]): r[1] for r in db.execute(
        text(f"SELECT cau_hoi_goc_id, trang_thai FROM so_tay_cau_sai WHERE nguoi_dung_id = :u AND cau_hoi_goc_id IN ({marks})"),
        {**params, "u": uid}).all()}
    kn_roots = {int(r[0]) for r in db.execute(
        text("SELECT cau_hoi_goc_id FROM nhat_ky_nang_luong_kinh_nghiem WHERE nguoi_dung_id = :u AND luot_lam_id = :l AND ly_do = 'kn_cung_co'"),
        {"u": uid, "l": luot_id}).all()}
    items = []
    for a in answers:
        q = questions[a["cau_hoi_id"]]
        parent = questions[q["cau_cha_id"]] if q["cau_cha_id"] else None
        confirmed = a["xac_nhan_luc"] is not None
        items.append({
            "thu_tu": a["thu_tu"],
            "cau_hoi": {"id": q["id"], "dang": q["dang"], "noi_dung": student_stem(q), "pinyin": q["pinyin"], "tep_hinh": q["tep_hinh"],
                        # Không gửi gợi ý trước khi Kiểm tra (mục 3.2): Sổ tay không ghi nhận mở gợi ý nên học viên
                        # xem gợi ý vẫn bị tính "tự làm đúng". Gợi ý mở (goi_mo) có trong kết quả sau khi Kiểm tra.
                        "tep_audio": q["tep_audio"], "mo_ta_hinh": q["mo_ta_hinh"], "ky_nang": q["ky_nang"], "nghia_cau": q["dich_nghia"] if q["dang"] == "sap_xep" else None},
            "ngu_lieu": parent and {"noi_dung": parent["noi_dung"], "pinyin": parent["pinyin"], "tep_hinh": parent["tep_hinh"],
                                    "tep_audio": parent["tep_audio"]},
            "phuong_an": _options_of(q, options, a["seed_xao"]),
            "tra_loi": {"phuong_an_chon_id": a["phuong_an_chon_id"], "van_ban": a["van_ban"]} if confirmed else None,
            "ket_qua": _feedback(q, options, a, states.get(q["ma_goc_id"]), q["ma_goc_id"] in kn_roots,
                                 _assisted_reason(db, uid, q["ma_goc_id"], a)) if confirmed else None,
        })
    done = all(i["ket_qua"] for i in items)
    result = None
    if done:
        so_dung = sum(1 for i in items if i["ket_qua"]["dung"])
        tong = len(items)
        got_e = int(
            db.execute(
                text("""SELECT COALESCE(SUM(so_luong), 0) FROM nhat_ky_nang_luong_kinh_nghiem
                        WHERE nguoi_dung_id = :u AND luot_lam_id = :l AND ly_do = 'hoi_so_tay'"""),
                {"u": uid, "l": luot_id},
            ).scalar_one()
        )
        no_energy_reason = None
        daily_limit_reached = False
        if not got_e and tong and (so_dung / tong) >= RECOVERY_MIN_RATIO:
            clean_right = self_correct_count(db, uid, luot_id)
            if (clean_right / tong) < RECOVERY_MIN_RATIO:
                no_energy_reason = "tro_giup"
            else:
                used_today = recoveries_today(db, uid)
                daily_limit_reached = used_today >= RECOVERY_DAILY_LIMIT
                if daily_limit_reached:
                    no_energy_reason = "het_luot"
                else:
                    cur_e, max_e = path_view.sync_user_energy(db, uid, auto_commit=False)
                    if cur_e >= max_e:
                        no_energy_reason = "day"
        result = {
            "so_dung": so_dung,
            "tong": tong,
            "ti_le_dung": round(100 * so_dung / tong) if tong else 0,
            "du_chuan_hoi": bool(tong and (so_dung / tong) >= RECOVERY_MIN_RATIO),
            "nang_luong_hoi": got_e,
            "cung_co": sum(1 for i in items if i["ket_qua"]["trang_thai_moi"] == "da_cung_co" and i["ket_qua"]["dung"]),
            "kn_cung_co": sum(1 for i in items if i["ket_qua"]["kn_cung_co"]),
            "het_luot_hoi_hom_nay": daily_limit_reached,
            "gioi_han_hoi_ngay": RECOVERY_DAILY_LIMIT,
            # Tải lại trang kết quả vẫn giải thích được vì sao đúng đủ 80% mà không hồi năng lượng
            "ly_do_khong_hoi": no_energy_reason,
        }
    return {"id": luot_id, "trang_thai": attempt["trang_thai"], "loai": attempt["loai_boc_cau"], "cau_hoi": items, "ket_qua": result,
            "nhiem_vu": missions.list_missions(db, uid)}


def check_answer(db: Session, luot_id: int, uid: int, body) -> dict:
    try:
        attempt = _attempt(db, luot_id, uid, for_update=True)
        if attempt["trang_thai"] != "dang_lam":
            raise ConflictError("Lượt ôn này đã kết thúc")
        answers = _answers(db, luot_id)
        answer = next((a for a in answers if a["cau_hoi_id"] == body.cau_hoi_id), None)
        if answer is None:
            raise RuleError("Câu hỏi không thuộc lượt này")
        questions, options = _load_questions(db, [body.cau_hoi_id])
        q = questions[body.cau_hoi_id]
        if answer["xac_nhan_luc"] is not None:  # gửi lặp: trả kết quả cũ kèm trạng thái đầy đủ
            root_id = q["ma_goc_id"]
            st_row = db.execute(
                text("SELECT trang_thai FROM so_tay_cau_sai WHERE nguoi_dung_id = :u AND cau_hoi_goc_id = :g"),
                {"u": uid, "g": root_id},
            ).scalar_one_or_none()
            kn_done = bool(db.execute(
                text("SELECT 1 FROM nhat_ky_nang_luong_kinh_nghiem WHERE nguoi_dung_id = :u AND cau_hoi_goc_id = :g AND ly_do = 'cung_co_so_tay'"),
                {"u": uid, "g": root_id},
            ).first())
            got_e = int(db.execute(
                text("SELECT COALESCE(SUM(so_luong), 0) FROM nhat_ky_nang_luong_kinh_nghiem WHERE nguoi_dung_id = :u AND luot_lam_id = :l AND ly_do = 'hoi_so_tay'"),
                {"u": uid, "l": luot_id},
            ).scalar_one())
            finished_dup = all(a["xac_nhan_luc"] is not None for a in answers)
            assisted = _assisted_reason(db, uid, root_id, answer)
            db.commit()
            return {
                "ket_qua": _feedback(q, options, answer, st_row, kn_done, assisted),
                "ket_thuc": finished_dup,
                "nang_luong_hoi": got_e,
                "het_luot_hoi_hom_nay": recoveries_today(db, uid) >= RECOVERY_DAILY_LIMIT,
                "gioi_han_hoi_ngay": RECOVERY_DAILY_LIMIT,
                "ly_do_khong_hoi": None,
            }
        option_id, van_ban = None, None
        if q["dang"] in CHOICE_TYPES:
            if body.phuong_an_chon_id is not None:
                if body.phuong_an_chon_id not in {o["id"] for o in _options_of(q, options, None)}:
                    raise RuleError("Phương án không thuộc câu hỏi")
                option_id = body.phuong_an_chon_id
        else:
            van_ban = (body.van_ban or "").strip() or None
        answer.update({"phuong_an_chon_id": option_id, "van_ban": van_ban})
        is_skipped = option_id is None and van_ban is None
        trang_thai_tt = "bo_qua" if is_skipped else "da_tra_loi"
        correct = (not is_skipped) and bool(_is_correct(q, answer, options))
        root = q["ma_goc_id"]
        note = db.execute(text("""SELECT trang_thai, han_on <= CURDATE() AS den_han FROM so_tay_cau_sai
                                  WHERE nguoi_dung_id = :u AND cau_hoi_goc_id = :g FOR UPDATE"""), {"u": uid, "g": root}).mappings().first()
        # "Tự làm đúng" (mục 2.1): trước khi trả lời, trong ngày chưa xem lời giải / chưa được Xiang giải thích câu gốc này
        viewed_today = bool(db.execute(text(f"SELECT {_assisted_sql(':g', 'NOW()')}"), {"u": uid, "g": root}).scalar())
        state = note["trang_thai"] if note else None
        not_counted = None
        if is_skipped:
            due = None  # chủ động bỏ qua không nâng củng cố nhưng cũng không tính là sai thêm lần mới
        elif not correct:
            state, due = "can_on", "CURDATE()"
        elif viewed_today or int(answer.get("muc_goi_y") or 0) > 0:
            due = None  # được hỗ trợ (lời giải / Xiang trong ngày, gợi ý) → giữ trạng thái để ôn lại lần sau
            not_counted = "tro_giup"
        elif state == "can_on":
            state, due = "cho_on_lai", "CURDATE() + INTERVAL 1 DAY"
        elif state == "cho_on_lai" and note and note["den_han"]:
            state, due = "da_cung_co", "NULL"
        else:
            due = None
            if state == "cho_on_lai":
                not_counted = "on_som"
        if due is not None:
            db.execute(text(f"""INSERT INTO so_tay_cau_sai (nguoi_dung_id, cau_hoi_goc_id, trang_thai, han_on, cap_nhat_luc)
                               VALUES (:u, :g, :t, {due}, NOW())
                               ON DUPLICATE KEY UPDATE trang_thai = :t, han_on = {due}, cap_nhat_luc = NOW()"""),
                       {"u": uid, "g": root, "t": state})
        kn_granted = False
        if state == "da_cung_co" and correct and due == "NULL":
            # KN củng cố chỉ cộng LẦN ĐẦU mỗi câu (khóa duy nhất người dùng × câu gốc): củng cố lại lần 2 không cộng nữa
            kn_granted = bool(db.execute(text("""INSERT IGNORE INTO nhat_ky_nang_luong_kinh_nghiem (nguoi_dung_id, luot_lam_id, ly_do, so_luong, cau_hoi_goc_id)
                               VALUES (:u, :l, 'kn_cung_co', 1, :g)"""), {"u": uid, "l": luot_id, "g": root}).rowcount)
        new_pbl = int(answer.get("phien_ban_luu") or 0) + 1
        db.execute(text("""UPDATE cau_tra_loi
                           SET phuong_an_chon_id = :o, van_ban = :v, trang_thai_thao_tac = :tt,
                               xac_nhan_luc = NOW(), phien_ban_luu = :pbl
                           WHERE id = :id"""),
                   {"o": option_id, "v": van_ban, "tt": trang_thai_tt, "pbl": new_pbl, "id": answer["id"]})
        db.execute(text("""INSERT INTO ket_qua_cham_cau_tra_loi (cau_tra_loi_id, lan, nguon, trang_thai, phien_ban_luu, diem)
                           VALUES (:a, 1, 'code', 'hoan_tat', :pbl, :d)"""),
                   {"a": answer["id"], "pbl": new_pbl, "d": 1 if correct else 0})
        answer.update({"diem": 1 if correct else 0, "xac_nhan_luc": True, "trang_thai_thao_tac": trang_thai_tt})
        db.execute(text("UPDATE luot_lam SET vi_tri_hien_tai = :v WHERE id = :id"), {"v": answer["thu_tu"] + 1, "id": luot_id})
        finished = all(a["xac_nhan_luc"] is not None for a in answers)
        energy_recovered = 0
        daily_limit_reached = False
        no_energy_reason = None  # 'tro_giup' | 'day' | 'het_luot' khi đủ câu đúng mà vẫn không được hồi
        if finished:
            db.execute(text("UPDATE luot_lam SET trang_thai = 'da_nop', nop_luc = NOW(), ly_do_nop = 'nop_tay' WHERE id = :id"),
                       {"id": luot_id})
            total_q = len(answers)
            clean_right = self_correct_count(db, uid, luot_id)
            raw_right = sum(1 for a in answers if a.get("diem") is not None and float(a["diem"]) >= 1)
            if total_q > 0 and (clean_right / total_q) < RECOVERY_MIN_RATIO <= (raw_right / total_q):
                no_energy_reason = "tro_giup"  # đúng đủ 80% nhưng có câu đã xem lời giải / hỏi Xiang trong ngày
            if total_q > 0 and (clean_right / total_q) >= RECOVERY_MIN_RATIO:
                db.execute(text("SELECT id FROM nguoi_dung WHERE id = :u FOR UPDATE"), {"u": uid})
                cur_e, max_e = path_view.sync_user_energy(db, uid, auto_commit=False)
                used_today = recoveries_today(db, uid)
                daily_limit_reached = used_today >= RECOVERY_DAILY_LIMIT
                if cur_e < max_e and not daily_limit_reached:
                    ins_e = db.execute(
                        text("""INSERT IGNORE INTO nhat_ky_nang_luong_kinh_nghiem (nguoi_dung_id, luot_lam_id, ly_do, so_luong)
                                VALUES (:u, :l, 'hoi_so_tay', 1)"""),
                        {"u": uid, "l": luot_id},
                    )
                    if ins_e.rowcount:
                        db.execute(text("UPDATE nguoi_dung SET nang_luong = nang_luong + 1 WHERE id = :u"), {"u": uid})
                        energy_recovered = 1
                elif cur_e >= max_e:
                    no_energy_reason = "day"
                else:
                    no_energy_reason = "het_luot"
        db.commit()
        return {"ket_qua": _feedback(q, options, answer, state, kn_granted, not_counted), "ket_thuc": finished, "nang_luong_hoi": energy_recovered,
                "het_luot_hoi_hom_nay": daily_limit_reached, "gioi_han_hoi_ngay": RECOVERY_DAILY_LIMIT,
                "ly_do_khong_hoi": no_energy_reason}
    except Exception:
        db.rollback()
        raise


def mark_solution_viewed(db: Session, luot_id: int, uid: int, cau_hoi_id: int) -> dict:
    """Ghi nhận thời điểm xem lời giải trong lượt ôn Sổ tay khi học viên chủ động bấm mở (AT45)."""
    try:
        _attempt(db, luot_id, uid, for_update=True)
        row = db.execute(
            text("SELECT id, xac_nhan_luc, trang_thai_thao_tac FROM cau_tra_loi WHERE luot_lam_id = :l AND cau_hoi_id = :q"),
            {"l": luot_id, "q": cau_hoi_id},
        ).mappings().first()
        if row is None:
            raise RuleError("Câu hỏi không thuộc lượt này")
        if row["xac_nhan_luc"] is None or row["trang_thai_thao_tac"] == "bo_qua":
            raise ConflictError("Chỉ mở lời giải sau khi đã trả lời và kiểm tra câu hỏi")
        db.execute(text("UPDATE cau_tra_loi SET xem_loi_giai_luc = COALESCE(xem_loi_giai_luc, NOW()) WHERE id = :id"), {"id": int(row["id"])})
        db.commit()
        return {"da_ghi_nhan": True}
    except Exception:
        db.rollback()
        raise


def abandon(db: Session, luot_id: int, uid: int) -> None:
    try:
        attempt = _attempt(db, luot_id, uid, for_update=True)
        if attempt["trang_thai"] == "dang_lam":
            db.execute(text("UPDATE luot_lam SET trang_thai = 'da_bo' WHERE id = :id"), {"id": luot_id})
        db.commit()
    except Exception:
        db.rollback()
        raise


def review_context(db: Session, luot_id: int, uid: int, cau_hoi_id: int) -> str:
    """Ngữ cảnh Hỏi Xiang: chỉ sau khi đã Kiểm tra câu đó (mục 6.1)."""
    _attempt(db, luot_id, uid)
    answer = next((a for a in _answers(db, luot_id) if a["cau_hoi_id"] == cau_hoi_id), None)
    if answer is None:
        raise RuleError("Câu hỏi không thuộc lượt này")
    if answer["xac_nhan_luc"] is None:
        raise ConflictError("Hỏi Xiang mở sau khi bấm Kiểm tra")
    if answer["trang_thai_thao_tac"] == "bo_qua":  # giống bài ôn thường: câu bỏ qua không mở Hỏi Xiang để tránh lộ đáp án
        raise ConflictError("Câu đã bỏ qua không mở Hỏi Xiang để tránh lộ đáp án")
    questions, options = _load_questions(db, [cau_hoi_id])
    q = questions[cau_hoi_id]
    parent = questions[q["cau_cha_id"]] if q["cau_cha_id"] else None
    owner = q["cau_cha_id"] if q["dang"] == "chon_bo_chung" else q["id"]
    opts = options[owner]["lua_chon"]
    shown = displayed_choice_labels(q, options, answer.get("seed_xao"), numbered=True)  # đúng thứ tự/nhãn trên màn hình
    label = {o["id"]: f"{lab}. {o['noi_dung'] or '(hình)'}" for lab, o in shown}
    lines = ["Ôn lại câu sai trong Sổ tay câu sai"]
    if parent and parent["noi_dung"]:
        lines.append(f"Ngữ liệu: {parent['noi_dung']}")
    lines.append(f"Đề: {q['noi_dung'] or '(không có chữ)'}")
    for key, name in (("pinyin", "Pinyin"), ("mo_ta_hinh", "Mô tả hình"), ("loi_nghe", "Lời nghe")):
        if q.get(key):
            lines.append(f"{name}: {q[key]}")
    if opts:
        lines.append("Phương án (đúng thứ tự và nhãn học viên thấy): " + " | ".join(label[o["id"]] for _, o in shown))
    if q["dang"] in CHOICE_TYPES:
        lines.append(f"Học viên chọn: {label.get(answer['phuong_an_chon_id'], 'bỏ qua')}")
        lines.append(f"Đáp án đúng: {label.get(correct_option_id(q, options), 'không rõ')}")
    else:
        lines.append(f"Học viên viết: {answer['van_ban'] or 'bỏ qua'}")
        lines.append("Đáp án chấp nhận: " + " / ".join(o["noi_dung"] for o in options[q["id"]]["chap_nhan"]))
    lines.append(f"Kết quả: {'Đúng' if answer['diem'] is not None and float(answer['diem']) >= 1 else 'Sai'}")
    for key, name in (("dich_nghia", "Dịch nghĩa"), ("giai_thich", "Giải thích")):
        if q.get(key):
            lines.append(f"{name}: {q[key]}")
    return "\n".join(lines)
