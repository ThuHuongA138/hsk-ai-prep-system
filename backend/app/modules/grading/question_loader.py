"""Nạp câu hỏi, ngữ liệu cha và phương án dùng chung cho mọi luồng làm bài của Học viên và Khách."""
import random
import re

from sqlalchemy import text
from sqlalchemy.orm import Session

from app.modules.common.sql_helpers import in_params

QUESTION_FIELDS = (
    "id, ma_goc_id, cau_cha_id, dang, cap_do_id, ky_nang, noi_dung, tep_audio, tep_hinh, mo_ta_hinh, "
    "loi_nghe, pinyin, dich_nghia, goi_y, giai_thich, dap_an_thu_tu, tu_bat_buoc, tieu_chi_mo_ta, diem_toi_da, nguong_dat, tu_vung_id"
)
_PIECE_SEP = re.compile(r"[／/]")
_PIECE_PUNCT = re.compile(r"[\s。？！，、；：.?!,;:　／/]")


def load_questions_by_ids(db: Session, ids: list[int]) -> tuple[dict[int, dict], dict[int, dict]]:
    """Nạp danh sách câu hỏi (kèm ngữ liệu cha nếu có) và các phương án theo cau_hoi_id."""
    if not ids:
        return {}, {}
    marks, params = in_params("q", ids)
    questions = {
        r["id"]: dict(r)
        for r in db.execute(text(f"SELECT {QUESTION_FIELDS} FROM cau_hoi WHERE id IN ({marks})"), params).mappings().all()
    }
    parent_ids = sorted({q["cau_cha_id"] for q in questions.values() if q["cau_cha_id"] and q["cau_cha_id"] not in questions})
    if parent_ids:
        marks, params = in_params("p", parent_ids)
        for r in db.execute(text(f"SELECT {QUESTION_FIELDS} FROM cau_hoi WHERE id IN ({marks})"), params).mappings().all():
            questions[r["id"]] = dict(r)

    all_ids = list(questions)
    marks, params = in_params("o", all_ids)
    options: dict[int, dict] = {i: {"lua_chon": [], "chap_nhan": []} for i in all_ids}
    for r in db.execute(
        text(f"""
            SELECT id, cau_hoi_id, vai_tro, thu_tu, la_dap_an_dung, noi_dung, tep_hinh
            FROM lua_chon_va_dap_an
            WHERE cau_hoi_id IN ({marks})
            ORDER BY cau_hoi_id, vai_tro, thu_tu
        """),
        params,
    ).mappings().all():
        bucket = "lua_chon" if r["vai_tro"] == "lua_chon" else "chap_nhan"
        options[r["cau_hoi_id"]][bucket].append(dict(r))
    return questions, options


def _resolve_versions(db: Session, items: list[dict], luot_id: int | None) -> list[dict]:
    """Chọn phiên bản câu hỏi học viên thực sự làm cho từng vị trí của bộ đề/bài học.

    Bộ đề gắn mã một phiên bản cụ thể; khi Giảng viên sửa câu (đăng phiên bản mới) hoặc ẩn câu lỗi,
    bài đã đăng phải dùng theo:
    - Lượt đã bắt đầu (`luot_id`): giữ đúng phiên bản đã gắn vào câu trả lời lúc bắt đầu (lịch sử không đổi);
      câu tính điểm không thuộc lượt đó thì bỏ (nó không có trong lượt).
    - Lượt mới (`luot_id` None): dùng phiên bản đang đăng mới nhất của câu gốc; câu gốc không còn bản đang đăng
      (đã ẩn hẳn) thì bỏ khỏi lượt mới. Câu ví dụ không tính điểm thì giữ bản đã gắn nếu không có bản đang đăng.
    """
    ids = [int(i["cau_hoi_id"]) for i in items]
    marks = ", ".join(f":q{i}" for i in range(len(ids)))
    params = {f"q{i}": v for i, v in enumerate(ids)}
    root_of = {int(r[0]): int(r[1]) for r in db.execute(
        text(f"SELECT id, ma_goc_id FROM cau_hoi WHERE id IN ({marks})"), params).all()}
    roots = sorted(set(root_of.values()))
    rmarks = ", ".join(f":r{i}" for i in range(len(roots)))
    rparams = {f"r{i}": v for i, v in enumerate(roots)}
    current = {int(r[0]): int(r[1]) for r in db.execute(text(f"""
        SELECT x.ma_goc_id, x.id FROM cau_hoi x
        WHERE x.ma_goc_id IN ({rmarks}) AND x.trang_thai = 'da_dang'
          AND x.phien_ban = (SELECT MAX(y.phien_ban) FROM cau_hoi y WHERE y.ma_goc_id = x.ma_goc_id AND y.trang_thai = 'da_dang')"""),
        rparams).all()}
    pinned: dict[int, int] = {}
    if luot_id is not None:
        pinned = {int(r[0]): int(r[1]) for r in db.execute(text("""
            SELECT c.ma_goc_id, a.cau_hoi_id FROM cau_tra_loi a JOIN cau_hoi c ON c.id = a.cau_hoi_id
            WHERE a.luot_lam_id = :l"""), {"l": luot_id}).all()}
    out = []
    for item in items:
        root = root_of.get(int(item["cau_hoi_id"]), int(item["cau_hoi_id"]))
        if luot_id is not None and not item["la_cau_vi_du"]:
            chosen = pinned.get(root)
        else:
            chosen = current.get(root) or (int(item["cau_hoi_id"]) if item["la_cau_vi_du"] else None)
        if chosen is not None:
            out.append({**item, "cau_hoi_id": chosen})
    return out


def load_set_items(db: Session, bo_de_id: int, luot_id: int | None = None,
                   resolve: bool = False) -> tuple[list[dict], dict[int, dict], dict[int, dict]]:
    """Nạp danh sách câu theo thứ tự của một bộ đề/bài học, kèm câu hỏi và phương án.

    `resolve=True` (luồng làm bài của Học viên): chọn phiên bản theo `_resolve_versions` — lượt mới dùng bản đang
    đăng mới nhất, lượt `luot_id` đã bắt đầu giữ bản đã gắn. Mặc định trả đúng mã đã lưu trong bộ đề (soạn đề)."""
    items = [
        dict(r)
        for r in db.execute(
            text("SELECT cau_hoi_id, thu_tu, phan, la_cau_vi_du FROM noi_dung_luyen_thi_cau_hoi WHERE bo_de_id = :id ORDER BY thu_tu"),
            {"id": bo_de_id},
        ).mappings().all()
    ]
    if items and resolve:
        items = _resolve_versions(db, items, luot_id)
    if not items:
        return [], {}, {}
    questions, options = load_questions_by_ids(db, [i["cau_hoi_id"] for i in items])
    number = 0
    for item in items:
        q = questions[item["cau_hoi_id"]]
        owner = questions[q["cau_cha_id"]] if q["cau_cha_id"] else q
        item["ky_nang"] = owner["ky_nang"]
        item["la_cau_vi_du"] = bool(item["la_cau_vi_du"])
        if not item["la_cau_vi_du"]:
            number += 1
            item["so_cau"] = number
        else:
            item["so_cau"] = None
    return items, questions, options


def _compact(text: str | None) -> str:
    return _PIECE_PUNCT.sub("", text or "")


def student_stem(q: dict) -> str | None:
    """Đề bài gửi cho Học viên. Câu Sắp xếp có đề dạng "A / B / C" (liệt kê mảnh, nhiều câu ghi đúng thứ tự đáp án)
    thì không gửi đề, vì các mảnh đã có trong phương án đã xáo — tránh lộ đáp án trên giao diện và F12."""
    text = q.get("noi_dung")
    if q.get("dang") == "sap_xep" and text and _PIECE_SEP.search(text):
        return None
    return text


def _scramble_pieces(q: dict, options: dict, opts: list[dict], seed: int | None) -> list[dict]:
    """Xáo mảnh câu Sắp xếp ổn định theo seed (mặc định theo mã câu); không bao giờ trả đúng thứ tự đáp án."""
    random.Random(seed or q["id"]).shuffle(opts)
    accepted = {_compact(o["noi_dung"]) for o in options[q["id"]].get("chap_nhan", [])}
    for _ in range(len(opts)):
        if len(opts) < 2 or _compact("".join(o["noi_dung"] or "" for o in opts)) not in accepted:
            break
        opts = opts[1:] + opts[:1]
    return opts


def shuffle_choice_options(q: dict, options: dict, seed: int | None) -> list[dict]:
    """Lấy danh sách phương án hiển thị công khai (ẩn cờ đáp án đúng) và xáo trộn ổn định theo seed."""
    owner_id = q["cau_cha_id"] if q["dang"] == "chon_bo_chung" else q["id"]
    opts = [
        {"id": o["id"], "noi_dung": o["noi_dung"], "tep_hinh": o["tep_hinh"]}
        for o in options[owner_id]["lua_chon"]
    ]
    if q["dang"] == "sap_xep":
        return _scramble_pieces(q, options, opts, seed)
    if q["dang"] != "dung_sai" and seed:
        random.Random(seed).shuffle(opts)
    return opts


def displayed_choice_labels(q: dict, options: dict, seed: int | None, numbered: bool) -> list[tuple[str, dict]]:
    """Phương án trắc nghiệm theo ĐÚNG thứ tự học viên nhìn thấy (cùng seed xáo trộn như lúc làm bài),
    kèm nhãn giống giao diện: số 1, 2, 3… (Ôn luyện, Sổ tay, Kiểm tra vượt) hoặc chữ A, B, C… (Thi thử).
    Dùng cho ngữ cảnh Hỏi Xiang để AI gọi đúng phương án học viên thấy trên màn hình."""
    owner_id = q["cau_cha_id"] if q["dang"] == "chon_bo_chung" else q["id"]
    full = {o["id"]: o for o in options[owner_id]["lua_chon"]}
    ordered = [full[o["id"]] for o in shuffle_choice_options(q, options, seed if q["dang"] != "sap_xep" else None) if o["id"] in full]
    letters = "ABCDEFGH"
    return [(str(i + 1) if numbered or i >= len(letters) else letters[i], o) for i, o in enumerate(ordered)]
