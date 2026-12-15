"""Bản đồ Ôn luyện của Học viên (mục 4.1): Kỹ năng → Cấp → Chủ đề → 5 ô.
    
- Chỉ hiện chủ đề/bài đang đăng. Chủ đề chưa có bài đăng → "Chưa xuất bản", không tạo tiến độ giả.
- Mở khóa: bài chưa xuất bản không chặn lộ trình. Chủ đề sau mở khi đạt bài cuối chủ đề trước hoặc đạt mọi bài đã đăng nếu chưa có bài cuối.
- Đạt = lượt đã nộp có mọi câu đúng (5/5, 10/10). Tiến độ tính theo bài gốc (mọi phiên bản).
- Vượt đến chủ đề: đạt kiểm tra vượt tới chủ đề T → các chủ đề trước T hiện "Đã vượt" (quyền bỏ qua, không phải đã học), T mở.
- Mở các cấp có bài của kỹ năng từ HSK 1 đến cấp Đánh giá đầu vào. Kỹ năng Viết có bài từ HSK 2. Cấp khác mở khi đạt
  "Bắt đầu cấp L" (mở L) hoặc "Vượt chặng L" (mở L+1), riêng từng kỹ năng (mục 4.2).
"""
from datetime import timedelta

from sqlalchemy import text
from sqlalchemy.orm import Session

from app.modules.mock_tests.services.readiness import SOURCE as PREP_SOURCE
from app.modules.placement.services.adaptive_rules import SKIP_PLACEMENT_NOTE, evaluate_placement_level

SKILLS = ("nghe", "doc", "tu_vung", "viet")
START_ORDER = {"nghe": 1, "doc": 1, "tu_vung": 1, "viet": 2}
LESSON_SIZE = {"bai": 5, "cuoi_chu_de": 10}
SUPPLEMENTAL_QUESTIONS_FROM = """
    FROM noi_dung_luyen_thi t
    JOIN noi_dung_luyen_thi b ON b.chu_de_id = t.ma_goc_id AND b.trang_thai = 'da_dang' AND b.loai IN ('bai', 'cuoi_chu_de')
    JOIN noi_dung_luyen_thi_cau_hoi i ON i.bo_de_id = b.id AND NOT i.la_cau_vi_du
    JOIN cau_hoi q ON q.id = i.cau_hoi_id
    JOIN cau_hoi p ON p.id = (SELECT x.id FROM cau_hoi x WHERE x.ma_goc_id = q.ma_goc_id AND x.trang_thai = 'da_dang'
                              ORDER BY x.phien_ban DESC LIMIT 1)
    LEFT JOIN cau_hoi cha ON cha.id = p.cau_cha_id
    WHERE t.loai = 'chu_de' AND t.loai_chu_de = 'bo_tro' AND t.trang_thai = 'da_dang'
      AND t.cap_do_id = COALESCE(p.cap_do_id, cha.cap_do_id) AND t.ky_nang = COALESCE(p.ky_nang, cha.ky_nang)
      AND p.dang IN ('chon_mot', 'dung_sai', 'chon_bo_chung', 'sap_xep', 'dien_chu')
      AND NOT EXISTS (
          SELECT 1 FROM cau_hoi x JOIN noi_dung_luyen_thi_cau_hoi j ON j.cau_hoi_id = x.id
          JOIN noi_dung_luyen_thi bai ON bai.id = j.bo_de_id AND bai.trang_thai = 'da_dang'
          JOIN noi_dung_luyen_thi chu_de ON chu_de.ma_goc_id = bai.chu_de_id AND chu_de.trang_thai = 'da_dang'
            AND chu_de.loai = 'chu_de' AND chu_de.loai_chu_de = 'chinh'
          WHERE x.ma_goc_id = p.ma_goc_id
      )"""
ENERGY_BY_ORDER = {1: 5, 2: 6, 3: 8, 4: 10}
ENERGY_TIERS = [
    {"cap": "HSK 1", "thu_tu": 1, "tran": 5},
    {"cap": "HSK 2", "thu_tu": 2, "tran": 6},
    {"cap": "HSK 3", "thu_tu": 3, "tran": 8},
    {"cap": "HSK 4", "thu_tu": 4, "tran": 10},
]


def max_energy_for_order(order: int | None) -> int:
    """Trần năng lượng tối đa mở rộng theo thứ tự cấp độ HSK chính thức của học viên (5 -> 6 -> 8 -> 10)."""
    return ENERGY_BY_ORDER.get(int(order or 1), 5)


def levels(db: Session) -> list[dict]:
    rows = db.execute(
        text("SELECT id, ma, ten, thu_tu, diem_toi_da_thi, diem_dat_thi FROM cap_do WHERE trang_thai = 'da_dang' ORDER BY thu_tu")
    ).mappings().all()
    return [dict(r) for r in rows]


def assessed_level_order(db: Session, uid: int, lv: list[dict] | None = None) -> int:
    """Thứ tự cấp HSK (1..4) từ bài Đánh giá trình độ đầu vào 11 câu của học viên (mặc định 1 nếu chưa đánh giá)."""
    if not uid:
        return 1
    lv = lv if lv is not None else levels(db)
    order_by_id = {int(l["id"]): int(l["thu_tu"]) for l in lv}
    cap_id = db.execute(
        text("""
            SELECT k.cap_de_xuat_id
            FROM ket_qua_xep_cap_dau_vao k
            JOIN luot_lam l ON l.id = k.luot_lam_id
            WHERE l.nguoi_dung_id = :u
              AND l.loai_boc_cau = 'danh_gia_dau_vao'
              AND k.trang_thai_phan_tich = 'xong'
              AND k.cap_de_xuat_id IS NOT NULL
            ORDER BY l.id DESC LIMIT 1
        """),
        {"u": uid},
    ).scalar_one_or_none()
    if cap_id is not None and int(cap_id) in order_by_id:
        return order_by_id[int(cap_id)]
    return 1


def placement_jump_locks(db: Session, uid: int, lv: list[dict] | None = None) -> tuple[int, set[str]]:
    """Trả về `(cấp_khảo_sát_thu_tu, tập_kỹ_nang_bị_khóa_nút_vượt)` tại cấp khởi điểm từ Khảo sát đầu vào."""
    if not uid or db is None:
        return 1, set()
    row = db.execute(
        text("""
            SELECT l.id AS luot_id, k.cap_de_xuat_id, k.ghi_chu_gioi_han
            FROM ket_qua_xep_cap_dau_vao k
            JOIN luot_lam l ON l.id = k.luot_lam_id
            WHERE l.nguoi_dung_id = :u
              AND l.loai_boc_cau = 'danh_gia_dau_vao'
              AND k.trang_thai_phan_tich = 'xong'
              AND k.cap_de_xuat_id IS NOT NULL
            ORDER BY l.id DESC LIMIT 1
        """),
        {"u": uid},
    ).mappings().first()
    if row is None:
        return 1, set()

    ans_rows = db.execute(
        text("""
            SELECT a.thu_tu, a.trang_thai_thao_tac, q.ky_nang, q.dang, q.nguong_dat,
                   c.thu_tu AS cap_thu_tu, v.diem
            FROM cau_tra_loi a
            JOIN cau_hoi q ON q.id = a.cau_hoi_id
            JOIN cap_do c ON c.id = q.cap_do_id
            LEFT JOIN v_ket_qua_hien_hanh v ON v.cau_tra_loi_id = a.id
            WHERE a.luot_lam_id = :l
            ORDER BY a.thu_tu
        """),
        {"l": int(row["luot_id"])},
    ).mappings().all()

    if not ans_rows:
        skipped = SKIP_PLACEMENT_NOTE in (row["ghi_chu_gioi_han"] or "") or True
        res = evaluate_placement_level([], skipped_survey=skipped)
        return int(res["cap_de_xuat_thu_tu"]), set(res["ky_nang_khoa_vuot"])

    outcomes = []
    for r in ans_rows:
        pass_mark = float(r["nguong_dat"] or 6.0) if r["dang"] in ("viet_mo", "dich_cau") else 1.0
        outcomes.append({
            "thu_tu": int(r["thu_tu"]),
            "ky_nang": r["ky_nang"],
            "trang_thai_thao_tac": r["trang_thai_thao_tac"],
            "dung": r["diem"] is not None and float(r["diem"]) >= pass_mark,
            "cap_thuc_te_thu_tu": int(r["cap_thu_tu"] or 1),
        })
    res = evaluate_placement_level(outcomes)
    return int(res["cap_de_xuat_thu_tu"]), set(res["ky_nang_khoa_vuot"])


def practiced_skill_orders(db: Session, uid: int, lv: list[dict]) -> dict[str, set[int]]:
    """Cấp × kỹ năng học viên đã từng làm bài Ôn luyện: luôn giữ mở để không khóa ngược bài đang học dở."""
    out: dict[str, set[int]] = {sk: set() for sk in SKILLS}
    if not uid:
        return out
    order_by_id = {int(l["id"]): int(l["thu_tu"]) for l in lv}
    for cap_id, sk in db.execute(
        text("""SELECT DISTINCT t.cap_do_id, t.ky_nang
                FROM luot_lam l
                JOIN noi_dung_luyen_thi b ON b.id = l.bo_de_id AND b.loai IN ('bai', 'cuoi_chu_de')
                JOIN noi_dung_luyen_thi t ON t.ma_goc_id = b.chu_de_id
                 AND t.loai = 'chu_de'
                 AND t.phien_ban = (SELECT MAX(x.phien_ban) FROM noi_dung_luyen_thi x WHERE x.ma_goc_id = b.chu_de_id)
                WHERE l.nguoi_dung_id = :u"""),
        {"u": uid},
    ).all():
        if sk in out and int(cap_id) in order_by_id:
            out[sk].add(order_by_id[int(cap_id)])
    return out


def level_open(level: dict, skill: str, opened: set[int] | None = None) -> bool:
    """Kiểm tra cấp `level` có được mở cho học viên hay không (HSK L mở các cấp 1..L, khóa các cấp > L)."""
    if opened is not None:
        return int(level["id"]) in opened
    return int(level["thu_tu"]) == START_ORDER[skill]


def level_tests(db: Session, uid: int, skill: str) -> dict:
    """Lượt Bắt đầu cấp / Vượt chặng đã đạt của Học viên ở một kỹ năng: {'bat_dau_cap': {cap_id}, 'vuot_chang': {cap_id}}."""
    out = {"bat_dau_cap": set(), "vuot_chang": set()}
    if not uid:
        return out
    for kind, cap in db.execute(
        text("""SELECT DISTINCT loai_boc_cau, cap_do_id FROM luot_lam
                WHERE nguoi_dung_id = :u AND ky_nang = :k AND loai_boc_cau IN ('bat_dau_cap', 'vuot_chang')
                  AND trang_thai = 'da_nop' AND ap_dung_luc IS NOT NULL"""),
        {"u": uid, "k": skill},
    ).all():
        out[kind].add(int(cap))
    return out


def _mock_exam_stats(db: Session, uid: int, lv: list[dict]) -> tuple[set[int], dict[int, float]]:
    """Thống kê các kỳ Thi thử đã nộp của học viên theo thứ tự cấp `thu_tu`:
    Trả về `(tập_thứ_tự_cấp_đã_thi_đạt, điểm_thi_cao_nhất_theo_thứ_tự_cấp)` khớp công thức chuẩn HSK."""
    if not uid or not lv:
        return set(), {}
    lv_by_id = {int(l["id"]): l for l in lv}
    rows = db.execute(
        text("""
            SELECT l.id AS luot_id, b.cap_do_id,
                   COALESCE(q.ky_nang, p.ky_nang) AS ky_nang,
                   COUNT(*) AS so_cau,
                   SUM(CASE WHEN v.diem IS NULL THEN 1 ELSE 0 END) AS cho_cham,
                   SUM(
                     CASE
                       WHEN v.diem IS NULL THEN 0
                       WHEN q.dang IN ('viet_mo', 'dich_cau')
                         THEN LEAST(1.0, v.diem / GREATEST(1.0, COALESCE(q.diem_toi_da, 10.0)))
                       ELSE v.diem
                     END
                   ) AS tong_ty_le
            FROM luot_lam l
            JOIN noi_dung_luyen_thi b ON b.id = l.bo_de_id
            -- Theo câu trả lời của lượt (mỗi câu tính điểm có đúng 1 dòng, đã gắn phiên bản lúc bắt đầu),
            -- không theo bo_de_cau_hoi: câu đã sửa/ẩn sau khi soạn đề sẽ không khớp mã và bị tính nhầm là chờ chấm
            JOIN cau_tra_loi a ON a.luot_lam_id = l.id
            JOIN cau_hoi q ON q.id = a.cau_hoi_id
            LEFT JOIN cau_hoi p ON p.id = q.cau_cha_id
            LEFT JOIN v_ket_qua_hien_hanh v ON v.cau_tra_loi_id = a.id
            WHERE l.nguoi_dung_id = :u
              AND b.loai = 'de_thi'
              AND COALESCE(b.nguon,'') <> :prep_source
              AND l.trang_thai = 'da_nop'
            GROUP BY l.id, b.cap_do_id, COALESCE(q.ky_nang, p.ky_nang)
        """),
        {"u": uid, "prep_source": PREP_SOURCE},
    ).mappings().all()

    by_attempt: dict[int, dict] = {}
    for r in rows:
        cid = int(r["cap_do_id"])
        if cid not in lv_by_id:
            continue
        att = by_attempt.setdefault(int(r["luot_id"]), {"cap_do_id": cid, "cho_cham": 0, "skills": []})
        att["cho_cham"] += int(r["cho_cham"] or 0)
        so_cau = int(r["so_cau"] or 0)
        if so_cau > 0:
            att["skills"].append(100.0 * float(r["tong_ty_le"] or 0.0) / so_cau)

    passed_orders: set[int] = set()
    best_by_order: dict[int, float] = {}
    for att in by_attempt.values():
        if att["cho_cham"] > 0 or not att["skills"]:
            continue
        level_meta = lv_by_id[att["cap_do_id"]]
        ord_no = int(level_meta["thu_tu"])
        max_exam = float(level_meta.get("diem_toi_da_thi") or (100 * len(att["skills"])))
        pass_exam = float(level_meta.get("diem_dat_thi") or (0.6 * max_exam))
        scale = max_exam / (100.0 * len(att["skills"]))
        total = round(sum(att["skills"]) * scale, 2)
        if total > best_by_order.get(ord_no, -1.0):
            best_by_order[ord_no] = total
        if total >= pass_exam:
            passed_orders.add(ord_no)

    return passed_orders, best_by_order


def _compute_proficiency_state(db: Session, uid: int, lv: list[dict]) -> dict:
    """Giữ cấp đã được cấp trước đây và thăng cấp khi Thi thử đạt chuẩn."""
    base_order = assessed_level_order(db, uid, lv)
    practiced = practiced_skill_orders(db, uid, lv)
    passed_exam_orders, best_exam_by_order = _mock_exam_stats(db, uid, lv)

    # Các lần tăng trần năng lượng đã ghi nhận là bằng chứng cấp đã từng được cấp.
    recorded_ceiling = ENERGY_BY_ORDER[1] + int(db.execute(
        text("""SELECT COALESCE(SUM(so_luong), 0) FROM nhat_ky_nang_luong_kinh_nghiem
                WHERE nguoi_dung_id = :u AND ly_do = 'thang_cap_nl'"""),
        {"u": uid},
    ).scalar_one() or 0) if uid else ENERGY_BY_ORDER[1]
    cur_order = max(
        (int(l["thu_tu"]) for l in lv if max_energy_for_order(l["thu_tu"]) <= recorded_ceiling),
        default=base_order,
    )
    cur_order = max(base_order, cur_order)
    sorted_orders = [int(l["thu_tu"]) for l in lv]
    # CHỦ ĐÍCH THIẾT KẾ (không phải lỗi): điều kiện dùng `>=` vì đỗ Thi thử HSK L nghĩa là
    # đã vượt qua cả các cấp thấp hơn (< L). Ví dụ đỗ HSK 3 => coi như đã qua HSK 1, HSK 2.
    # Nhờ đó học viên đỗ cấp cao không bị kẹt phải làm lại "Bắt đầu cấp" từng cấp dưới.
    # Nếu học viên từng thi đỗ ở một cấp `e_ord >= cur_order`, nâng tới cấp kế sau `e_ord`
    for idx, ord_no in enumerate(sorted_orders):
        if ord_no < cur_order or idx + 1 >= len(sorted_orders):
            continue
        exam_passed = any(p >= ord_no for p in passed_exam_orders)
        if exam_passed:
            cur_order = sorted_orders[idx + 1]
        else:
            break

    open_orders = {order for order in sorted_orders if order <= cur_order}
    return {
        "cur_order": cur_order,
        "skill_orders": {skill: open_orders | practiced[skill] for skill in SKILLS},
        "passed_exam_orders": passed_exam_orders,
        "best_exam_by_order": best_exam_by_order,
    }


def opened_levels(db: Session, uid: int, skill: str, lv: list[dict] | None = None) -> set[int]:
    """Các cấp đã mở qua khảo sát, Thi thử hoặc tiến độ học được giữ từ trước."""
    lv = lv if lv is not None else levels(db)
    if not lv:
        return set()
    # Danh sách riêng của kỹ năng Viết bắt đầu từ HSK 2, nhưng trình độ chung vẫn xét từ HSK 1.
    all_levels = lv if int(lv[0]["thu_tu"]) == 1 else levels(db)
    state = _compute_proficiency_state(db, uid, all_levels)
    allowed_orders = state["skill_orders"].get(skill, set())
    return {int(l["id"]) for l in lv if int(l["thu_tu"]) in allowed_orders
            and int(l["thu_tu"]) >= START_ORDER[skill]
            and (int(l["thu_tu"]) < 3 or int(l["thu_tu"]) <= state["cur_order"])}


def current_proficiency(db: Session, uid: int, lv: list[dict] | None = None) -> dict | None:
    """Trình độ HSK chính thức hiện tại của Học viên + thông tin tiến độ & điều kiện thăng lên cấp tiếp theo."""
    lv = lv if lv is not None else levels(db)
    if not lv:
        return None
    state = _compute_proficiency_state(db, uid, lv)
    cur_ord = state["cur_order"]
    chosen = next((l for l in lv if int(l["thu_tu"]) == cur_ord), lv[0])
    next_lv = next((l for l in lv if int(l["thu_tu"]) > cur_ord), None)

    diem_toi_da = int(chosen.get("diem_toi_da_thi") or 200)
    diem_dat = int(chosen.get("diem_dat_thi") or 120)
    best_cur = state["best_exam_by_order"].get(cur_ord)
    skills_at_next = (
        sum(1 for sk in SKILLS if int(next_lv["thu_tu"]) in state["skill_orders"].get(sk, set()))
        if next_lv else len(SKILLS)
    )

    return {
        "id": int(chosen["id"]),
        "ma": chosen["ma"],
        "ten": chosen["ten"],
        "thu_tu": cur_ord,
        "diem_toi_da_thi": diem_toi_da,
        "diem_dat_thi": diem_dat,
        "diem_thi_cao_nhat": best_cur,
        "cap_tiep_theo": next_lv["ten"] if next_lv else None,
        "so_ky_nang_vuot_cap": skills_at_next,
        # Giữ quyền HSK 2 của kỹ năng đã từng học ở cấp đó.
        "mo_theo_ky_nang": {
            sk: [l["ten"] for l in lv if int(l["thu_tu"]) in state["skill_orders"].get(sk, set())
                 and int(l["thu_tu"]) >= START_ORDER[sk]
                 and (int(l["thu_tu"]) < 3 or int(l["thu_tu"]) <= cur_ord)]
            for sk in SKILLS
        },
        "tong_ky_nang": len(SKILLS),
        "quy_tac_thang_cap": (
            f"Hoàn thành 100% Ôn luyện {chosen['ten']} rồi Thi thử đạt ≥ {diem_dat}/{diem_toi_da} điểm để mở khóa {next_lv['ten']}."
            if next_lv
            else "Bạn đã mở khóa trọn vẹn cấp độ cao nhất trên hệ thống (HSK 4)."
        ),
    }


def review_progress(db: Session, uid: int, cap_do_id: int) -> dict:
    progress = {"tong_bai": 0, "da_dat": 0, "da_vuot": 0}
    for skill in SKILLS:
        lessons = summarize(build_map(db, uid, cap_do_id, skill))
        progress["tong_bai"] += lessons["so_bai"]
        progress["da_dat"] += lessons["da_xong"]
        progress["da_vuot"] += lessons["da_vuot"]
    return progress


def lesson_progress(db: Session, uid: int, lesson_roots: list[int]) -> dict[int, dict]:
    """Theo bài gốc: đã đạt chưa, đã có lượt nộp chưa, lượt đang làm (nếu có)."""
    if not lesson_roots:
        return {}
    marks = ", ".join(f":r{i}" for i in range(len(lesson_roots)))
    params = {f"r{i}": v for i, v in enumerate(lesson_roots)}
    params["u"] = uid
    rows = db.execute(
        text(f"""
            SELECT b.ma_goc_id, l.id, l.trang_thai,
                   COUNT(a.id) AS tong,
                   SUM(
                     CASE
                       WHEN q.dang IN ('viet_mo', 'dich_cau') THEN IF(v.diem >= COALESCE(q.nguong_dat, 6.0), 1, 0)
                       WHEN v.diem >= 1 THEN 1
                       ELSE 0
                     END
                   ) AS dung
            FROM luot_lam l
            JOIN noi_dung_luyen_thi b ON b.id = l.bo_de_id
            LEFT JOIN cau_tra_loi a ON a.luot_lam_id = l.id
            LEFT JOIN cau_hoi q ON q.id = a.cau_hoi_id
            LEFT JOIN v_ket_qua_hien_hanh v ON v.cau_tra_loi_id = a.id
            WHERE l.nguoi_dung_id = :u AND b.ma_goc_id IN ({marks}) AND l.trang_thai IN ('dang_lam', 'da_nop')
            GROUP BY b.ma_goc_id, l.id, l.trang_thai
        """),
        params,
    ).mappings().all()
    out: dict[int, dict] = {}
    for r in rows:
        p = out.setdefault(r["ma_goc_id"], {"dat": False, "da_nop": False, "luot_dang_lam": None})
        if r["trang_thai"] == "dang_lam":
            p["luot_dang_lam"] = r["id"]
        else:
            p["da_nop"] = True
            if r["tong"] and int(r["dung"] or 0) == int(r["tong"]):
                p["dat"] = True
    return out


def skip_targets(db: Session, uid: int) -> set[int]:
    """Chủ đề gốc mà Học viên đã đạt kiểm tra vượt tới (đã áp dụng quyền)."""
    if not uid:
        return set()
    rows = db.execute(
        text("""SELECT DISTINCT t.ma_goc_id FROM luot_lam l JOIN noi_dung_luyen_thi t ON t.id = l.chu_de_dich_id
                WHERE l.nguoi_dung_id = :u AND l.loai_boc_cau = 'vuot_chu_de' AND l.trang_thai = 'da_nop'
                  AND l.ap_dung_luc IS NOT NULL"""),
        {"u": uid},
    ).all()
    return {int(r[0]) for r in rows}


def land_offset(db: Session, cap_do_id: int, skill: str) -> int:
    """Số chủ đề đang đăng có bài của cùng kỹ năng ở các cấp thấp hơn → đánh số chủ đề liên tục qua các cấp."""
    return int(db.execute(
        text("""SELECT COUNT(*) FROM noi_dung_luyen_thi t JOIN cap_do c ON c.id = t.cap_do_id
                WHERE t.loai = 'chu_de' AND t.loai_chu_de = 'chinh' AND t.ky_nang = :k
                  AND t.trang_thai = 'da_dang' AND c.trang_thai = 'da_dang'
                  AND c.thu_tu < (SELECT thu_tu FROM cap_do WHERE id = :c)
                  AND EXISTS(SELECT 1 FROM noi_dung_luyen_thi b WHERE b.chu_de_id = t.ma_goc_id AND b.loai IN ('bai', 'cuoi_chu_de')
                             AND b.trang_thai = 'da_dang')"""),
        {"k": skill, "c": cap_do_id},
    ).scalar_one())


def level_passed_over(db: Session, uid: int, cap_do_id: int, skill: str) -> bool:
    """Chỉ khi đạt Vượt chặng (vuot_chang) ở chính cấp L hoặc cao hơn mới tính là vượt qua cấp L.
    Đạt Bắt đầu cấp (bat_dau_cap) ở cấp trên chỉ mở cấp trên, KHÔNG tự động gắn nhãn 'Đã vượt' cho cấp dưới (mục 6 NV.docx)."""
    if not uid:
        return False
    lv = levels(db)
    order = {l["id"]: l["thu_tu"] for l in lv}
    here = order.get(cap_do_id)
    if here is None:
        return False
    passed = level_tests(db, uid, skill)
    return any(order.get(c, 0) >= here for c in passed["vuot_chang"])


def build_map(db: Session, uid: int, cap_do_id: int, skill: str) -> list[dict]:
    lands = [dict(r) for r in db.execute(
        text("""SELECT id, ma_goc_id, ten, muc_tieu, vi_tri FROM noi_dung_luyen_thi
                WHERE loai = 'chu_de' AND loai_chu_de = 'chinh' AND cap_do_id = :c AND ky_nang = :k AND trang_thai = 'da_dang'
                ORDER BY vi_tri IS NULL, vi_tri, id"""),
        {"c": cap_do_id, "k": skill},
    ).mappings().all()]
    lessons_by_land: dict[int, list[dict]] = {}
    for land in lands:
        lessons_by_land[land["ma_goc_id"]] = [dict(r) for r in db.execute(
            text("""SELECT b.id, b.ma_goc_id, b.loai, b.vi_tri, b.ten, b.muc_tieu,
                           (SELECT COUNT(*) FROM noi_dung_luyen_thi_cau_hoi i WHERE i.bo_de_id = b.id) AS so_cau
                    FROM noi_dung_luyen_thi b WHERE b.chu_de_id = :t AND b.loai IN ('bai', 'cuoi_chu_de') AND b.trang_thai = 'da_dang'
                    ORDER BY b.vi_tri"""),
            {"t": land["ma_goc_id"]},
        ).mappings().all()]
    progress = lesson_progress(db, uid, [l["ma_goc_id"] for ls in lessons_by_land.values() for l in ls])
    # Vượt đến chủ đề (mục 4.2): đạt kiểm tra vượt tới chủ đề T → mọi chủ đề trước T là "Đã vượt"
    skipped_to = skip_targets(db, uid)
    roots = [land["ma_goc_id"] for land in lands]
    skip_until = max((roots.index(g) for g in skipped_to if g in roots), default=0)
    if level_passed_over(db, uid, cap_do_id, skill):  # đã vượt lên cấp cao hơn → cả cấp này là "Đã vượt"
        skip_until = len(lands)

    result, open_land = [], True
    number = land_offset(db, cap_do_id, skill)  # số thứ tự chủ đề liên tục theo kỹ năng (chủ đề chưa có bài không đánh số)
    for li, land in enumerate(lands):
        lessons = lessons_by_land[land["ma_goc_id"]]
        skipped = li < skip_until
        slots, prev_ok = [], open_land or skipped
        for pos in range(1, 6):
            lesson = next((l for l in lessons if l["vi_tri"] == pos), None)
            if lesson is None:
                slots.append({"vi_tri": pos, "loai": "cuoi_chu_de" if pos == 5 else "bai", "trang_thai": "chua_xuat_ban"})
                continue
            p = progress.get(lesson["ma_goc_id"], {})
            if p.get("dat"):
                state = "da_xong"
            elif skipped:  # chủ đề đã vượt: mọi ô chưa xong đều "Đã vượt", kể cả ô đang làm dở (vẫn làm tiếp được)
                state = "da_vuot"
            elif not prev_ok:
                state = "khoa"
            elif p.get("luot_dang_lam"):
                state = "dang_lam"
            elif p.get("da_nop"):
                state = "chua_dat"
            else:
                state = "chua_hoc"
            slots.append({
                "vi_tri": pos, "loai": lesson["loai"], "ma_goc_id": lesson["ma_goc_id"], "ten": lesson["ten"],
                "muc_tieu": lesson["muc_tieu"], "so_cau": int(lesson["so_cau"]) or LESSON_SIZE[lesson["loai"]], "trang_thai": state,
                "luot_dang_lam": p.get("luot_dang_lam"),
            })
            prev_ok = bool(p.get("dat")) or skipped
        final_state = slots[-1]["trang_thai"]
        harvested = final_state == "da_xong" or (
            final_state == "chua_xuat_ban"
            and bool(lessons)
            and all(slot["trang_thai"] in ("da_xong", "chua_xuat_ban") for slot in slots)
        )
        if lessons:
            number += 1
        result.append({
            "ma_goc_id": land["ma_goc_id"], "ten": land["ten"], "muc_tieu": land["muc_tieu"],
            "so_thu_tu": number if lessons else None,
            "mo": open_land or skipped, "co_bai": bool(lessons), "thu_hoach": harvested, "da_vuot": skipped, "o": slots,
        })
        open_land = harvested or (open_land and not lessons) or li + 1 <= skip_until
    return result


def topic_skip_locked(db: Session, uid: int, level: dict, skill: str, lands: list[dict]) -> bool:
    base_order, locked_skills = placement_jump_locks(db, uid)
    if int(level["thu_tu"]) != base_order or skill not in locked_skills:
        return False
    first_topic = next((land for land in lands if land["co_bai"]), None)
    return first_topic is None or any(
        slot["trang_thai"] not in ("da_xong", "chua_xuat_ban") for slot in first_topic["o"]
    )


def summarize(lands: list[dict]) -> dict:
    lessons = [o for land in lands for o in land["o"] if o["trang_thai"] != "chua_xuat_ban"]
    nxt = None
    # Bài tiếp theo = ô chưa xong đầu tiên ở chủ đề đang mở xa nhất (đã vượt tới chủ đề sau thì Xiang đứng ở chủ đề sau),
    # không lùi về các ô còn lại của chủ đề đã vượt.
    for land in reversed(lands):
        if not land["mo"] or land.get("da_vuot"):
            continue
        for o in land["o"]:
            if o["trang_thai"] in ("dang_lam", "chua_dat", "chua_hoc"):
                nxt = {
                    "chu_de": land["ten"],
                    **{k: o[k] for k in ("ma_goc_id", "ten", "vi_tri", "loai", "trang_thai")},
                    "luot_dang_lam": o.get("luot_dang_lam"),
                }
                break
        if nxt:
            break
    return {
        "so_bai": len(lessons),
        "da_xong": sum(o["trang_thai"] == "da_xong" for o in lessons),
        "da_vuot": sum(o["trang_thai"] == "da_vuot" for o in lessons),
        "bai_tiep": nxt,
    }


def streak_days(db: Session, uid: int) -> int:
    """Tính ngày có lượt học hoặc thi đã nộp và có câu trả lời, trừ khảo sát đầu vào."""
    today = db.execute(text("SELECT CURDATE()")).scalar_one()
    days = [r[0] for r in db.execute(
        text("""SELECT DISTINCT DATE(l.nop_luc) AS d FROM luot_lam l
                WHERE l.nguoi_dung_id = :u AND l.trang_thai = 'da_nop' AND l.nop_luc IS NOT NULL
                  AND COALESCE(l.loai_boc_cau, '') <> 'danh_gia_dau_vao'
                  AND EXISTS(SELECT 1 FROM cau_tra_loi a WHERE a.luot_lam_id = l.id
                             AND (a.trang_thai_thao_tac = 'da_tra_loi'
                                  OR a.phuong_an_chon_id IS NOT NULL OR a.van_ban IS NOT NULL))
                ORDER BY d DESC LIMIT 400"""),
        {"u": uid},
    ).all()]
    if not days or (today - days[0]).days > 1:
        return 0
    count, expected = 0, days[0]
    for d in days:
        if d != expected:
            break
        count += 1
        expected = d - timedelta(days=1)
    return count


def max_energy_for_user(db: Session, uid: int, trinh_do: dict | None = None) -> int:
    """Tính trần năng lượng tối đa hiện tại của học viên theo trình độ HSK chính thức (5 / 6 / 8 / 10)."""
    td = trinh_do if trinh_do is not None else current_proficiency(db, uid)
    return max_energy_for_order(td["thu_tu"] if td else 1)


def sync_user_energy(
    db: Session,
    uid: int,
    max_e: int | None = None,
    auto_commit: bool = False,
) -> tuple[int, int]:
    """Đồng bộ bình năng lượng của học viên (giữ cân bằng tuyệt đối giữa số dư và sổ cái `nhat_ky_thuong` - `cau_tra_loi`):
    1) Mở rộng bình năng lượng (`thang_cap_nl`) ngay khi học viên thăng lên cấp HSK mới (5 -> 6 -> 8 -> 10).
    2) Tự động hồi đầy bình năng lượng (`hoi_ngay`) vào đầu ngày mới nếu chưa bị trừ năng lượng nào trong hôm nay.
    """
    target_max = int(max_e if max_e is not None else max_energy_for_user(db, uid))
    cur = int(db.execute(text("SELECT nang_luong FROM nguoi_dung WHERE id = :u"), {"u": uid}).scalar_one())
    granted_up = int(
        db.execute(
            text("SELECT COALESCE(SUM(so_luong), 0) FROM nhat_ky_nang_luong_kinh_nghiem WHERE nguoi_dung_id = :u AND ly_do = 'thang_cap_nl'"),
            {"u": uid},
        ).scalar_one()
    )
    prev_ceiling = 5 + granted_up
    need_up = target_max > prev_ceiling
    need_daily = False
    if not need_up and cur < target_max:
        has_daily = db.execute(
            text("SELECT 1 FROM nhat_ky_nang_luong_kinh_nghiem WHERE nguoi_dung_id = :u AND ly_do = 'hoi_ngay' AND tao_luc >= CURDATE() LIMIT 1"),
            {"u": uid},
        ).first()
        if not has_daily:
            spent_today = db.execute(
                text("""SELECT 1 FROM cau_tra_loi a JOIN luot_lam l ON l.id = a.luot_lam_id
                        WHERE l.nguoi_dung_id = :u AND a.nang_luong_tru > 0 AND a.xac_nhan_luc >= CURDATE() LIMIT 1"""),
                {"u": uid},
            ).first()
            need_daily = spent_today is None
    if not need_up and not need_daily:
        return cur, target_max

    cur = int(db.execute(text("SELECT nang_luong FROM nguoi_dung WHERE id = :u FOR UPDATE"), {"u": uid}).scalar_one())
    granted_up = int(
        db.execute(
            text("SELECT COALESCE(SUM(so_luong), 0) FROM nhat_ky_nang_luong_kinh_nghiem WHERE nguoi_dung_id = :u AND ly_do = 'thang_cap_nl'"),
            {"u": uid},
        ).scalar_one()
    )
    prev_ceiling = 5 + granted_up
    changed = False

    if target_max > prev_ceiling:
        add_up = max(0, min(target_max - cur, target_max - prev_ceiling))
        if add_up > 0:
            db.execute(
                text("INSERT INTO nhat_ky_nang_luong_kinh_nghiem (nguoi_dung_id, ly_do, so_luong) VALUES (:u, 'thang_cap_nl', :n)"),
                {"u": uid, "n": add_up},
            )
            db.execute(
                text("UPDATE nguoi_dung SET nang_luong = nang_luong + :n WHERE id = :u"),
                {"u": uid, "n": add_up},
            )
            cur += add_up
            changed = True

    if cur < target_max:
        has_daily = db.execute(
            text("SELECT 1 FROM nhat_ky_nang_luong_kinh_nghiem WHERE nguoi_dung_id = :u AND ly_do = 'hoi_ngay' AND tao_luc >= CURDATE() LIMIT 1"),
            {"u": uid},
        ).first()
        spent_today = db.execute(
            text("""SELECT 1 FROM cau_tra_loi a JOIN luot_lam l ON l.id = a.luot_lam_id
                    WHERE l.nguoi_dung_id = :u AND a.nang_luong_tru > 0 AND a.xac_nhan_luc >= CURDATE() LIMIT 1"""),
            {"u": uid},
        ).first()
        if not has_daily and spent_today is None:
            add_day = target_max - cur
            ins = db.execute(
                text("INSERT IGNORE INTO nhat_ky_nang_luong_kinh_nghiem (nguoi_dung_id, ly_do, so_luong) VALUES (:u, 'hoi_ngay', :n)"),
                {"u": uid, "n": add_day},
            )
            if ins.rowcount:
                db.execute(
                    text("UPDATE nguoi_dung SET nang_luong = nang_luong + :n WHERE id = :u"),
                    {"u": uid, "n": add_day},
                )
                cur += add_day
                changed = True

    if changed and auto_commit:
        db.commit()
    return cur, target_max


def energy_and_kn(db: Session, uid: int) -> dict:
    td = current_proficiency(db, uid)
    max_e = max_energy_for_order(td["thu_tu"] if td else 1)
    energy, max_e = sync_user_energy(db, uid, max_e=max_e, auto_commit=True)
    kn = int(
        db.execute(
            text("SELECT COALESCE(SUM(so_luong), 0) FROM nhat_ky_nang_luong_kinh_nghiem WHERE nguoi_dung_id = :u AND ly_do LIKE 'kn\\_%'"),
            {"u": uid},
        ).scalar_one()
    )
    if td is not None:
        td["nang_luong_toi_da"] = max_e
        td["tran_nang_luong_tiep"] = max_energy_for_order(td["thu_tu"] + 1) if td.get("cap_tiep_theo") else None
    return {
        "nang_luong": energy,
        "nang_luong_toi_da": max_e,
        "bang_tran_nang_luong": ENERGY_TIERS,
        "kn": kn,
        "chuoi_ngay": streak_days(db, uid),
        "trinh_do": td,
    }


def overview(db: Session, uid: int) -> dict:
    lv = levels(db)
    skills = []
    for skill in SKILLS:
        opened = opened_levels(db, uid, skill, lv)
        mine = [l for l in lv if level_open(l, skill, opened)]
        # cấp đang học: cấp mở cao nhất (đã mở bằng kiểm tra thì học tiếp ở đó)
        level = mine[-1] if mine else None
        if level is None:
            skills.append({"ky_nang": skill, "cap_do": None, "so_bai": 0, "da_xong": 0, "bai_tiep": None})
            continue
        s = summarize(build_map(db, uid, level["id"], skill))
        skills.append({"ky_nang": skill, "cap_do": {"id": level["id"], "ten": level["ten"]}, **s})
    stats = energy_and_kn(db, uid)
    level = stats["trinh_do"]
    review = review_progress(db, uid, level["id"]) if level else None
    return {
        **stats, "ky_nang": skills,
        "tien_do_on_luyen": review,
    }


def skill_levels(db: Session, skill: str) -> list[dict]:
    """Các cấp có kỹ năng này."""
    return [l for l in levels(db) if l["thu_tu"] >= START_ORDER[skill]]


def skill_path(db: Session, uid: int, skill: str, cap_do_id: int | None) -> dict:
    lv = skill_levels(db, skill)
    opened = opened_levels(db, uid, skill, lv)
    tabs = []
    for level in lv:
        is_open = level_open(level, skill, opened)
        info = {"id": level["id"], "ten": level["ten"], "mo": is_open}
        if is_open:
            info.update(summarize(build_map(db, uid, level["id"], skill)))
        tabs.append(info)
    chosen = next((l for l in lv if l["id"] == cap_do_id), None) if cap_do_id else None
    if chosen is None:
        mine = [l for l in lv if level_open(l, skill, opened)]
        chosen = mine[-1] if mine else (lv[0] if lv else None)
    chosen_open = bool(chosen) and level_open(chosen, skill, opened)
    if chosen_open:
        lands = build_map(db, uid, chosen["id"], skill)
    elif chosen:
        lands = [locked_preview(land) for land in build_map(db, 0, chosen["id"], skill)]
    else:
        lands = []
    vuot_bi_khoa = chosen_open and topic_skip_locked(db, uid, chosen, skill, lands)
    return {
        **energy_and_kn(db, uid), "ky_nang": skill,
        "cap_do": chosen and {"id": chosen["id"], "ten": chosen["ten"], "thu_tu": chosen["thu_tu"], "mo": chosen_open},
        "cap": tabs, "chu_de": lands, "kiem_tra_cap": None,
        "vuot_bi_khoa": vuot_bi_khoa,
        "bai_tiep": summarize(lands)["bai_tiep"] if lands and chosen_open else None,
    }


def locked_preview(land: dict) -> dict:
    """Chủ đề của cấp chưa mở: giữ tên/mục tiêu để xem trước, mọi ô khóa, không có tiến độ."""
    slots = [o if o["trang_thai"] == "chua_xuat_ban" else {**o, "trang_thai": "khoa", "luot_dang_lam": None} for o in land["o"]]
    return {**land, "mo": False, "da_vuot": False, "thu_hoach": False, "o": slots}
