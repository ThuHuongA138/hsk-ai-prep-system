"""Các hàm thuần (Pure Functions) cho bài Đánh giá trình độ đầu vào 11 câu + Adaptive Retest 4 câu.

- Cấu trúc đề chính cố định (29 điểm, không trắc nghiệm khoanh bừa):
  * HSK 1 (2 câu, 1đ/câu = 2đ): Nghe, Đọc/Từ vựng (HSK 3.0 chuẩn 1 không có Viết).
  * HSK 2 (3 câu, 2đ/câu = 6đ): Nghe, Đọc/Từ vựng, Viết/Ngữ pháp.
  * HSK 3 (3 câu, 3đ/câu = 9đ): Nghe, Đọc/Từ vựng, Viết/Ngữ pháp (bỏ Pinyin ở Đọc & Viết).
  * HSK 4 (3 câu, 4đ/câu = 12đ): Nghe, Đọc/Từ vựng, Viết/Ngữ pháp.
- Quy tắc 3 bước:
  1) Xác định `targetLevel` theo tổng điểm (0–4: HSK 1, 5–11: HSK 2, 12–21: HSK 3, 22–29: HSK 4),
     kèm điều kiện sàn: phải đúng >= 1 câu tại `targetLevel` (trừ trường hợp 0/3 HSK 3 nhưng >= 2/3 HSK 4
     được mở khóa Retest HSK 3 lên HSK 4).
  2) Chốt chặn nền tảng (Adaptive Retest 4 câu cho cấp 1..targetLevel-1 có 0 câu đúng):
     - Đạt >= 3/4 câu: xác nhận gõ nhầm, cho đi tiếp.
     - Đạt <= 2/4 câu: chốt cứng trình độ ở cấp vừa Retest và khóa toàn bộ nút Vượt ở cấp đó.
  3) Đánh giá điểm yếu & Khóa/Mở nút "Vượt chủ đề 10/10" tại cấp cuối X:
     - Nghe(X) đúng -> mở Nghe; sai -> khóa Nghe.
     - Đọc(X) đúng -> mở cả Đọc & Từ vựng; sai -> khóa cả Đọc & Từ vựng.
     - Viết(X): X=1 ẩn mục Viết; X in {2,3,4}: đúng -> mở Viết, sai -> khóa Viết.
- Đặc điểm thiết kế: KHÔNG truy cập CSDL, KHÔNG gọi AI, đầu vào -> đầu ra hoàn toàn tất định.
"""
from typing import Literal

ActionState = Literal["chua_thao_tac", "da_tra_loi", "bo_qua", "loi_ky_thuat"]

TOTAL_QUESTIONS = 11
RETEST_SIZE = 4
MAX_SCORE = 29

INTRO_REQUIRED_PLACEMENT_NOTE = "Kết quả khảo sát yêu cầu hoàn thành Bắt đầu từ số 0 trước khi học HSK 1."
SKIP_PLACEMENT_NOTE = "Học viên chọn Bỏ qua khảo sát — Bắt đầu từ con số 0 (HSK 1, khóa toàn bộ nút Vượt)."

FIXED_LEVEL_QUOTAS: tuple[tuple[int, int], ...] = ((1, 2), (2, 3), (3, 3), (4, 3))
QUOTA_BY_LEVEL: dict[int, int] = dict(FIXED_LEVEL_QUOTAS)
WEIGHT_BY_LEVEL: dict[int, int] = {1: 1, 2: 2, 3: 3, 4: 4}
PLACEMENT_QUESTION_TYPES: tuple[str, ...] = ("dien_chu", "sap_xep")

MAIN_SKILL_SLOTS: dict[int, tuple[str, ...]] = {
    1: ("nghe", "doc"),
    2: ("nghe", "doc", "viet"),
    3: ("nghe", "doc", "viet"),
    4: ("nghe", "doc", "viet"),
}
RETEST_SKILL_SLOTS: dict[int, dict[str, int]] = {
    1: {"nghe": 2, "doc": 2},
    2: {"nghe": 1, "doc": 1, "viet": 2},
    3: {"nghe": 1, "doc": 1, "viet": 2},
}
FIXED_SLOT_LEVELS: dict[int, int] = {
    1: 1,
    2: 1,
    3: 2,
    4: 2,
    5: 2,
    6: 3,
    7: 3,
    8: 3,
    9: 4,
    10: 4,
    11: 4,
}
_SLOT_ORDER = {"nghe": 0, "doc": 1, "viet": 2}


def skill_bucket(ky_nang: str | None) -> str:
    """Gộp `tu_vung` vào nhóm `doc` (Đọc hiểu & Từ vựng) theo ma trận khảo sát."""
    if ky_nang == "tu_vung":
        return "doc"
    return str(ky_nang or "doc")


def _level_skills(level_order: int) -> tuple[str, ...]:
    return ("nghe", "doc", "tu_vung") if level_order == 1 else ("nghe", "doc", "tu_vung", "viet")


def select_fixed_paper_questions(candidates: list[dict]) -> list[dict]:
    """Chọn tất định đúng 11 câu cố định (HSK 1: Nghe, Đọc; HSK 2–4: Nghe, Đọc, Viết) theo đúng thứ tự."""
    valid = [
        c
        for c in candidates
        if c.get("dang") in PLACEMENT_QUESTION_TYPES and int(c.get("cap_thu_tu") or 0) in QUOTA_BY_LEVEL
    ]
    valid.sort(
        key=lambda c: (
            int(c["cap_thu_tu"]),
            _SLOT_ORDER.get(skill_bucket(c.get("ky_nang")), 9),
            int(c.get("ma_goc_id") or c["id"]),
            int(c["id"]),
        )
    )

    by_bucket: dict[tuple[int, str], list[dict]] = {}
    for item in valid:
        lv = int(item["cap_thu_tu"])
        sk = skill_bucket(item.get("ky_nang"))
        by_bucket.setdefault((lv, sk), []).append(item)

    selected: list[dict] = []
    missing: list[str] = []
    for lv, slots in MAIN_SKILL_SLOTS.items():
        for sk in slots:
            pool = by_bucket.get((lv, sk), [])
            if not pool:
                missing.append(f"HSK {lv} thiếu câu {sk}")
            else:
                selected.append(pool.pop(0))

    if missing:
        raise ValueError("Đề khảo sát đầu vào cố định chưa đủ 11 câu (" + ", ".join(missing) + ").")
    return selected


def select_retest_questions(
    candidates: list[dict],
    level_order: int,
    exclude_ids: set[int] | None = None,
) -> list[dict]:
    """Chọn tất định 4 câu Retest cho cấp `level_order` (1, 2 hoặc 3), loại bỏ các câu đã dùng ở đề chính."""
    quotas = RETEST_SKILL_SLOTS.get(int(level_order))
    if not quotas:
        raise ValueError(f"Không hỗ trợ Retest cho HSK {level_order}.")

    excluded = set(exclude_ids or ())
    valid = [
        c
        for c in candidates
        if c.get("dang") in PLACEMENT_QUESTION_TYPES
        and int(c.get("cap_thu_tu") or 0) == int(level_order)
        and int(c["id"]) not in excluded
    ]
    valid.sort(
        key=lambda c: (
            _SLOT_ORDER.get(skill_bucket(c.get("ky_nang")), 9),
            int(c.get("ma_goc_id") or c["id"]),
            int(c["id"]),
        )
    )

    by_bucket: dict[str, list[dict]] = {}
    for item in valid:
        by_bucket.setdefault(skill_bucket(item.get("ky_nang")), []).append(item)

    selected: list[dict] = []
    missing: list[str] = []
    for sk in ("nghe", "doc", "viet"):
        need = quotas.get(sk, 0)
        if not need:
            continue
        pool = by_bucket.get(sk, [])
        if len(pool) < need:
            missing.append(f"HSK {level_order} thiếu {need - len(pool)}/{need} câu Retest {sk}")
        else:
            selected.extend(pool[:need])

    if missing:
        raise ValueError("Chưa đủ 4 câu Retest (" + ", ".join(missing) + ").")
    return selected


def _score_to_target(score: int) -> int:
    if score <= 4:
        return 1
    if score <= 11:
        return 2
    if score <= 21:
        return 3
    return 4


def _is_right_outcome(o: dict) -> bool:
    return o.get("trang_thai_thao_tac") == "da_tra_loi" and bool(o.get("dung"))


def _split_outcomes(
    outcomes: list[dict],
    retest_outcomes: list[dict] | None,
) -> tuple[list[dict], list[dict]]:
    if retest_outcomes is not None:
        return list(outcomes), list(retest_outcomes)
    main: list[dict] = []
    retest: list[dict] = []
    for o in outcomes:
        thu_tu = o.get("thu_tu")
        if o.get("la_retest") or (thu_tu is not None and int(thu_tu) > TOTAL_QUESTIONS):
            retest.append(o)
        else:
            main.append(o)
    return main, retest


def evaluate_placement_level(
    outcomes: list[dict],
    retest_outcomes: list[dict] | None = None,
    skipped_survey: bool = False,
) -> dict:
    """Đếm câu đúng, tính điểm thang 29, xét Retest 4 câu và quyết định khóa/mở nút Vượt 10/10."""
    main_outcomes, extra_retest = _split_outcomes(outcomes, retest_outcomes)
    if skipped_survey or (not main_outcomes and not extra_retest):
        locked = list(_level_skills(1))
        return {
            "cap_de_xuat_thu_tu": 1,
            "cap_muc_tieu_tho": 1,
            "tong_diem": 0,
            "diem_toi_da": MAX_SCORE,
            "bo_qua_khao_sat": True,
            "can_retest_cap": None,
            "retest_da_lam": [],
            "dung_theo_cap": {1: 0, 2: 0, 3: 0, 4: 0},
            "tong_theo_cap": {1: 0, 2: 0, 3: 0, 4: 0},
            "bo_qua_theo_cap": {1: 0, 2: 0, 3: 0, 4: 0},
            "dat_theo_cap": {1: False, 2: False, 3: False, 4: False},
            "nguong_theo_cap": _threshold_labels({1: 2, 2: 3, 3: 3, 4: 3}),
            "ky_nang_khoa_vuot": locked,
            "ky_nang_mo_vuot": [],
            "ly_do_xep_cap": "Bạn chọn Bỏ qua khảo sát — Bắt đầu từ con số 0 tại HSK 1 (khóa toàn bộ nút Vượt chủ đề).",
        }

    dung = {1: 0, 2: 0, 3: 0, 4: 0}
    tong = {1: 0, 2: 0, 3: 0, 4: 0}
    bo_qua = {1: 0, 2: 0, 3: 0, 4: 0}
    tech = {1: 0, 2: 0, 3: 0, 4: 0}
    raw_score = 0
    valid_max_score = 0

    for o in main_outcomes:
        lv = max(1, min(4, int(o.get("cap_thuc_te_thu_tu") or 1)))
        st = o.get("trang_thai_thao_tac")
        if st == "loi_ky_thuat":
            tech[lv] += 1
            continue
        tong[lv] += 1
        weight = WEIGHT_BY_LEVEL[lv]
        valid_max_score += weight
        if st == "bo_qua":
            bo_qua[lv] += 1
        elif _is_right_outcome(o):
            dung[lv] += 1
            raw_score += weight

    scaled_score = (
        0
        if valid_max_score == 0
        else (raw_score if valid_max_score == MAX_SCORE else round(raw_score * MAX_SCORE / valid_max_score))
    )

    # Bước 1: Xác định targetLevel từ tổng điểm, bảo đảm có ít nhất 1 câu đúng tại targetLevel
    # (ngoại lệ HSK 3 = 0 nhưng HSK 4 >= 2 vẫn được mở khóa Retest HSK 3 lên HSK 4).
    raw_target = _score_to_target(scaled_score)
    if dung[3] == 0 and dung[4] >= 2:
        raw_target = 4
    while raw_target > 1 and dung[raw_target] == 0:
        raw_target -= 1

    # Bước 2: Chốt chặn nền tảng (Adaptive Retest 4 câu cho từng cấp < raw_target có 0 câu đúng).
    retest_by_level: dict[int, list[dict]] = {}
    for ro in extra_retest:
        rlv = max(1, min(4, int(ro.get("cap_thuc_te_thu_tu") or 1)))
        retest_by_level.setdefault(rlv, []).append(ro)

    can_retest_cap: int | None = None
    retest_summary: list[dict] = []
    passed_retest_levels: list[int] = []
    failed_retest_level: int | None = None

    for lv in range(1, raw_target):
        if tong[lv] == 0 or dung[lv] > 0:
            continue
        rows_lv = retest_by_level.get(lv, [])
        if len(rows_lv) < RETEST_SIZE:
            can_retest_cap = lv
            break
        r_valid = sum(1 for r in rows_lv if r.get("trang_thai_thao_tac") != "loi_ky_thuat")
        r_right = sum(1 for r in rows_lv if _is_right_outcome(r))
        passed = r_valid > 0 and (r_right >= 3 if r_valid == RETEST_SIZE else r_right * 4 >= 3 * r_valid)
        retest_summary.append({
            "cap_thu_tu": lv,
            "dung": r_right,
            "tong": r_valid,
            "dat": passed,
        })
        if passed:
            passed_retest_levels.append(lv)
        else:
            failed_retest_level = lv
            break

    if can_retest_cap is not None:
        final_level = can_retest_cap
    elif failed_retest_level is not None:
        final_level = failed_retest_level
    else:
        # Trường hợp hổng kép nhưng vượt qua toàn bộ Retest (vd. TC18 nếu đậu cả HSK 1 & 2 và đúng 3/3 HSK 3–4):
        # cộng bù trọng số các cấp nền vừa chứng minh đậu Retest để không hạ oan khỏi HSK 4.
        if passed_retest_levels and raw_target < 4 and dung[4] >= 2:
            credited = scaled_score + sum(WEIGHT_BY_LEVEL[rlv] * QUOTA_BY_LEVEL[rlv] for rlv in passed_retest_levels)
            if _score_to_target(min(MAX_SCORE, credited)) == 4:
                raw_target = 4
        final_level = raw_target

    # Bước 3: Khóa / Mở nút Vượt chủ đề 10/10 theo các câu ở cấp cuối `final_level`
    locked_skills = jump_locked_skills_from_placement(
        main_outcomes,
        final_level,
        skipped_survey=False,
        failed_retest=(failed_retest_level is not None),
    )
    available = _level_skills(final_level)
    unlocked_skills = [sk for sk in available if sk not in locked_skills]

    disp_tot = {lv: (tong[lv] if tong[lv] > 0 else max(0, QUOTA_BY_LEVEL[lv] - tech[lv])) for lv in (1, 2, 3, 4)}
    dat_theo_cap = {
        lv: (lv <= final_level and (dung[lv] > 0 or lv in passed_retest_levels))
        for lv in (1, 2, 3, 4)
    }
    reason = _build_placement_reason(
        final_level,
        raw_target,
        scaled_score,
        valid_max_score,
        dung,
        disp_tot,
        retest_summary,
        failed_retest_level,
        locked_skills,
        unlocked_skills,
    )
    return {
        "cap_de_xuat_thu_tu": final_level,
        "cap_muc_tieu_tho": raw_target,
        "tong_diem": scaled_score,
        "diem_tho": raw_score,
        "diem_toi_da": MAX_SCORE,
        "bo_qua_khao_sat": False,
        "can_retest_cap": can_retest_cap,
        "retest_da_lam": retest_summary,
        "dung_theo_cap": dung,
        "tong_theo_cap": disp_tot,
        "bo_qua_theo_cap": bo_qua,
        "dat_theo_cap": dat_theo_cap,
        "nguong_theo_cap": _threshold_labels(disp_tot),
        "ky_nang_khoa_vuot": locked_skills,
        "ky_nang_mo_vuot": unlocked_skills,
        "ly_do_xep_cap": reason,
    }


def jump_locked_skills_from_placement(
    outcomes: list[dict],
    final_order: int,
    skipped_survey: bool = False,
    failed_retest: bool = False,
) -> list[str]:
    """Trả danh sách kỹ năng bị KHÓA nút Vượt 10/10 tại cấp khởi điểm `final_order` (HSK 1..4)."""
    available = _level_skills(final_order)
    if skipped_survey or failed_retest:
        return list(available)

    locked: list[str] = []
    at_level = [
        o
        for o in outcomes
        if int(o.get("cap_thuc_te_thu_tu") or 1) == int(final_order)
        and not o.get("la_retest")
        and (o.get("thu_tu") is None or int(o["thu_tu"]) <= TOTAL_QUESTIONS)
    ]

    for bucket, targets in (("nghe", ("nghe",)), ("doc", ("doc", "tu_vung")), ("viet", ("viet",))):
        if bucket == "viet" and final_order == 1:
            continue
        matched = [
            o
            for o in at_level
            if skill_bucket(o.get("ky_nang")) == bucket and o.get("trang_thai_thao_tac") != "loi_ky_thuat"
        ]
        # Nếu có câu hợp lệ ở cấp X mà không làm đúng câu nào thuộc nhóm kỹ năng đó -> khóa nút Vượt
        if matched and not any(_is_right_outcome(o) for o in matched):
            locked.extend(targets)

    return [sk for sk in available if sk in locked]


def _threshold_labels(tot: dict[int, int]) -> dict[int, str]:
    return {
        1: f"1đ/câu · đạt nền ({tot[1]} câu)",
        2: f"2đ/câu · tổng 5–11đ ({tot[2]} câu)",
        3: f"3đ/câu · tổng 12–21đ ({tot[3]} câu)",
        4: f"4đ/câu · tổng 22–29đ ({tot[4]} câu)",
    }


def _build_placement_reason(
    final_level: int,
    raw_target: int,
    score: int,
    valid_max_score: int,
    d: dict[int, int],
    t: dict[int, int],
    retest_summary: list[dict],
    failed_retest_level: int | None,
    locked_skills: list[str],
    unlocked_skills: list[str],
) -> str:
    if valid_max_score == 0:
        return "Các câu khảo sát gặp lỗi kỹ thuật, chưa đủ dữ liệu đánh giá. Đề xuất bắt đầu ôn ở HSK 1."

    skill_vi = {"nghe": "Nghe", "doc": "Đọc", "tu_vung": "Từ vựng", "viet": "Viết"}
    score_txt = f"{score}/{MAX_SCORE} điểm"
    detail_txt = ", ".join(f"HSK {lv}: {d[lv]}/{t[lv]}" for lv in (1, 2, 3, 4))

    if failed_retest_level is not None:
        r = next((x for x in retest_summary if x["cap_thu_tu"] == failed_retest_level), None)
        r_txt = f"{r['dung']}/{r['tong']}" if r else "≤ 2/4"
        return (
            f"Bạn đạt {score_txt} ở bài 11 câu ({detail_txt}), nhưng khi kiểm tra xác nhận nền HSK {failed_retest_level} "
            f"chỉ đạt {r_txt} câu (cần ≥ 3/4). Hệ thống chốt lộ trình tại HSK {failed_retest_level} và khóa nút Vượt chủ đề "
            "để bạn củng cố chắc kiến thức nền."
        )

    retest_note = ""
    if retest_summary:
        passed_txt = ", ".join(f"HSK {r['cap_thu_tu']} ({r['dung']}/{r['tong']})" for r in retest_summary if r["dat"])
        if passed_txt:
            retest_note = f" Đã xác nhận vượt qua bài kiểm tra nền {passed_txt}."

    lock_note = ""
    if locked_skills:
        lock_names = ", ".join(skill_vi[s] for s in locked_skills)
        if unlocked_skills:
            open_names = ", ".join(skill_vi[s] for s in unlocked_skills)
            lock_note = f" Tại HSK {final_level}, mở nút Vượt 10/10 cho {open_names}; tạm khóa nút Vượt ở {lock_names} để học tuần tự."
        else:
            lock_note = f" Tại HSK {final_level}, tạm khóa nút Vượt 10/10 ở {lock_names} để củng cố từ Chủ đề 1."
    elif unlocked_skills:
        lock_note = f" Bạn được mở nút Vượt 10/10 cho toàn bộ kỹ năng tại HSK {final_level}."

    if final_level == 1 and raw_target > 1:
        return (
            f"Bạn đạt {score_txt} ({detail_txt}), nhưng chưa đạt đủ điều kiện nền tại cấp cao hơn nên được xếp vào HSK 1."
            f"{lock_note}"
        )

    return f"Bạn đạt {score_txt} ({detail_txt}), đủ điều kiện bắt đầu lộ trình HSK {final_level}.{retest_note}{lock_note}"


def propose_starting_level_order(
    outcomes: list[dict],
    retest_outcomes: list[dict] | None = None,
    skipped_survey: bool = False,
) -> int:
    """Tính cấp bắt đầu HSK 1–4 từ kết quả khảo sát theo luật tất định."""
    return int(evaluate_placement_level(outcomes, retest_outcomes, skipped_survey=skipped_survey)["cap_de_xuat_thu_tu"])


def skill_reached_levels(outcomes: list[dict]) -> dict[str, int]:
    """Cấp cao nhất (1..4) làm đúng ở từng kỹ năng; 0 = có làm nhưng chưa đúng câu nào."""
    best: dict[str, int] = {}
    for o in outcomes:
        kn = o.get("ky_nang")
        if not kn or o.get("trang_thai_thao_tac") == "loi_ky_thuat":
            continue
        reached = int(o.get("cap_thuc_te_thu_tu") or 1) if _is_right_outcome(o) else 0
        best[kn] = max(best.get(kn, 0), reached)
    return best


def weak_skills_by_level(outcomes: list[dict], proposed_order: int) -> list[str]:
    """Kỹ năng yếu = kỹ năng có cấp đạt cao nhất thấp hơn cấp được xếp và có câu sai/bỏ qua ở <= cấp được xếp."""
    target = int(proposed_order)
    best = skill_reached_levels(outcomes)
    missed_within_level: set[str] = set()
    for o in outcomes:
        kn = o.get("ky_nang")
        if not kn or o.get("trang_thai_thao_tac") == "loi_ky_thuat":
            continue
        lv = int(o.get("cap_thuc_te_thu_tu") or 1)
        if lv <= target and not _is_right_outcome(o):
            missed_within_level.add(kn)

    weak = [kn for kn, lv in best.items() if lv < target and (lv == 0 or kn in missed_within_level)]
    return sorted(weak, key=lambda kn: best[kn])
