"""Nâng cấp toàn diện kho dữ liệu Hệ thống Luyện thi HSK lên chuẩn HSK 3.0 (thi chính thức từ 13/12/2026) cho HSK 1–4.

Thực hiện trọn gói 4 hạng mục (an toàn khi chạy lại nhiều lần / idempotent, giữ nguyên 100% lịch sử lượt làm cũ):
1. Cập nhật thang điểm cấp độ HSK 2 lên 300/180 (có phần Viết) và nạp mở rộng kho Từ điển lên ≥ 2.000 từ chuẩn HSK 3.0
   (HSK 1: ~300 từ, HSK 1–2: ~500 từ, HSK 1–3: ~1.000 từ, HSK 1–4: ~2.000 từ — 100% có Pinyin, nghĩa Việt và câu ví dụ).
2. Nạp 8 Chủ đề Bài Ôn Luyện HSK 3.0 mới (32 bài học + 8 kiểm tra cuối chủ đề = 200 câu hỏi mới kèm âm thanh đối thoại đa giọng).
3. Nạp 110 câu Viết thi thử HSK 2 (`sap_xep` & `dien_chu`), chuẩn hóa toàn bộ 40 Đề thi thử HSK 1–4 theo đúng khung đề HSK 3.0:
   - HSK 1: 20 Nghe + 20 Đọc = 40 câu (40 phút, 200 điểm)
   - HSK 2: 25 Nghe + 25 Đọc + 10 Viết = 60 câu (60 phút, 300 điểm; đề đã có lượt làm cũ tạo phiên bản 2 đúng nghiệp vụ)
   - HSK 3: 30 Nghe + 30 Đọc + 10 Viết = 70 câu (85 phút, 300 điểm)
   - HSK 4: 32 Nghe + 32 Đọc + 6 Viết = 70 câu (85 phút, 300 điểm)
   Đồng thời tổng hợp song song băng Nghe MP3 liên tiếp khớp chính xác từng câu Nghe cho toàn bộ đề cập nhật.
4. Xuất bản bộ Tài liệu PDF "Đề cương Cấu trúc đề & Từ vựng chuẩn HSK 3.0" cho cả 4 cấp HSK 1–4 và gắn vào bài ôn.
"""
import asyncio
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
import warnings

warnings.filterwarnings("ignore")
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from sqlalchemy import text

from app.database.session import SessionLocal
from app.integrations.ai.config import current_ai_config
from app.modules.exam_authoring.repositories import exam_rows
from app.modules.exam_authoring.services import exam_service
from app.modules.exam_authoring.services.ai_media_service import make_audio
from app.modules.materials.endpoints.lecturer_materials import MaterialIn
from app.modules.materials.services import material_service
from app.modules.practice_authoring.services import path_service
from app.modules.questions.schemas.question_payload import QuestionIn
from app.modules.questions.services.question_status import publish_question
from app.modules.questions.services.save_question import create_question
from app.modules.search.services import search_service
from app.storage.private_files import save_document
from scripts._sim_exam_helper import (
    CACHE_DIR,
    PCM_RATE,
    UPLOADS,
    ZH_NUM,
    _cache_file,
    _synth_one,
    clean_tts_text,
    encode_mp3,
    parse_dialogue,
    silence,
)
from scripts.tai_lieu_pdf import StudyPdf

BACKEND = Path(__file__).resolve().parents[1]
DATA_DIR = BACKEND / "scripts" / "data"
DOC_SOURCE = "Biên soạn theo Đề cương HSK 3.0 chính thức (CTI thi chính thức từ 13/12/2026)"


def _place_mc(options: list[str], slot: int) -> list[dict]:
    right = options[0]
    others = list(options[1:])
    idx = slot % len(options)
    others.insert(idx, right)
    return [{"noi_dung": o, "la_dap_an_dung": i == idx} for i, o in enumerate(others)]


# ---------------------------------------------------------------- 1. Cấp độ & Từ vựng 2.000 từ HSK 3.0

def upgrade_levels_and_vocab(db, uid: int, levels: dict[str, int]) -> int:
    # HSK 2 bản HSK 3.0 có 3 kỹ năng (Nghe 100 + Đọc 100 + Viết 100 = 300 điểm, mốc đạt 180)
    db.execute(
        text("UPDATE cap_do SET diem_toi_da_thi = 300, diem_dat_thi = 180 WHERE ma = 'HSK2'")
    )
    db.commit()

    f123 = DATA_DIR / "tu_vung_hsk30_cap123.json"
    f4 = DATA_DIR / "tu_vung_hsk30_cap4.json"
    words_in = json.loads(f123.read_text(encoding="utf-8"))["tu"] + json.loads(f4.read_text(encoding="utf-8"))["tu"]

    existing_han = {r[0].strip() for r in db.execute(text("SELECT chu_han FROM tu_vung")).all()}
    added = 0
    for w in words_in:
        han = str(w["chu_han"]).strip()
        py = str(w["pinyin"]).strip()
        cap = str(w["cap"]).strip()
        if not han or not py or han in existing_han:
            continue
        db.execute(
            text("""
                INSERT INTO tu_vung (chu_han, pinyin, nghia, cap_do_id, vd_cau, vd_pinyin, vd_nghia, trang_thai, nguoi_tao_id)
                VALUES (:h, :p, :n, :c, :vc, :vp, :vn, 'xuat_ban', :u)
            """),
            {
                "h": han,
                "p": py,
                "n": str(w["nghia"]).strip()[:255],
                "c": levels[cap],
                "vc": str(w["vd_cau"]).strip(),
                "vp": str(w["vd_pinyin"]).strip(),
                "vn": str(w["vd_nghia"]).strip(),
                "u": uid,
            },
        )
        existing_han.add(han)
        added += 1

    db.commit()
    search_service._cache["at"] = 0.0
    print(f"✓ Kho Từ điển HSK 3.0: bổ sung +{added} từ mới (tổng từ xuất bản hiện có = {len(existing_han)} từ).")
    return added


# ---------------------------------------------------------------- 2. Lộ trình 8 Chủ đề Bài Ôn Luyện HSK 3.0

def upgrade_practice_lands(db, uid: int, levels: dict[str, int], nhom_map: dict[str, int], bundle: dict) -> tuple[int, int]:
    lands = bundle["practice_lands"]
    pending = []
    audio_jobs = []

    for land in lands:
        cap = int(land["cap"])
        level_id = levels[f"HSK{cap}"]
        skill = land["ky_nang"]
        exists = db.execute(
            text("SELECT 1 FROM noi_dung_luyen_thi WHERE loai = 'chu_de' AND cap_do_id = :c AND ky_nang = :k AND ten = :t AND trang_thai = 'da_dang' LIMIT 1"),
            {"c": level_id, "k": skill, "t": land["ten"]},
        ).first()
        if exists:
            print(f"· Bỏ qua chủ đề đã đăng: HSK {cap} ({skill}) · {land['ten']}")
            continue
        for b in land["bai"]:
            for it in b["items"]:
                if skill == "nghe" and not it.get("tep_audio"):
                    audio_jobs.append((cap, it))
        for it in land["cuoi_chu_de_moi"]:
            if skill == "nghe" and not it.get("tep_audio"):
                audio_jobs.append((cap, it))
        pending.append((cap, level_id, skill, land))

    if not pending:
        return 0, 0

    if audio_jobs:
        print(f"Đang tổng hợp song song {len(audio_jobs)} tệp âm thanh đối thoại cho Bài ôn Nghe HSK 3.0...")
        def _synth_q(job):
            cap, item = job
            item["tep_audio"] = make_audio(item["loi_nghe"], plays=(2 if cap <= 3 else 1), slow=(cap <= 2))
        with ThreadPoolExecutor(max_workers=6) as pool:
            list(pool.map(_synth_q, audio_jobs))

    slot_counter = 0
    lands_added, qs_added = 0, 0

    for cap, level_id, skill, land in pending:
        def _save_practice_q(spec: dict) -> int:
            nonlocal slot_counter, qs_added
            dang = spec["dang"]
            nhom_id = nhom_map.get(spec["nhom"]) or next(iter(nhom_map.values()))
            kwargs = dict(
                dang=dang,
                cap_do_id=level_id,
                ky_nang=skill,
                dung_on_luyen=True,
                dung_thi_thu=False,
                nguon_noi_dung="tu_soan",
                nhom_kien_thuc_id=nhom_id,
                noi_dung=spec["noi_dung"],
                pinyin=spec.get("pinyin"),
                dich_nghia=spec["dich_nghia"],
                goi_y=spec.get("goi_y"),
                goi_y_2=spec.get("goi_y_2"),
                giai_thich=spec.get("giai_thich"),
            )
            if dang == "chon_mot":
                slot_counter += 1
                kwargs["phuong_an"] = _place_mc(spec["raw_opts"], slot_counter)
                if skill == "nghe":
                    kwargs["loi_nghe"] = spec["loi_nghe"]
                    kwargs["tep_audio"] = spec["tep_audio"]
            elif dang == "sap_xep":
                pieces = [str(x).strip() for x in (spec.get("manh") or spec.get("manh_ghep") or []) if str(x).strip()]
                joined = "".join(pieces)
                acc = [str(x).strip() for x in (spec.get("dap_an") or spec.get("dap_an_chap_nhan") or []) if str(x).strip()]
                if joined and joined not in acc:
                    acc.insert(0, joined)
                kwargs["phuong_an"] = [{"noi_dung": p, "la_dap_an_dung": False} for p in pieces]
                kwargs["dap_an_chap_nhan"] = acc
            elif dang == "dien_chu":
                acc = [str(x).strip() for x in (spec.get("dap_an") or spec.get("dap_an_chap_nhan") or []) if str(x).strip()]
                kwargs["dap_an_chap_nhan"] = acc
            else:
                raise ValueError(f"Dạng bài ôn không hỗ trợ: {dang}")

            qid = create_question(db, QuestionIn(**kwargs), uid)
            publish_question(db, qid, uid)
            qs_added += 1
            return qid

        lesson_rows = []
        all_qids = []
        for b in land["bai"]:
            qids = [_save_practice_q(it) for it in b["items"]]
            lesson_rows.append((b["ten"], qids))
            all_qids.extend(qids)

        new_final = [_save_practice_q(it) for it in land["cuoi_chu_de_moi"]]
        review_picks = [all_qids[i] for i in (0, 4, 8, 12, 16)]
        final_10 = new_final + review_picks

        land_id = path_service.create_land(
            db,
            SimpleNamespace(cap_do_id=level_id, ky_nang=skill, ten=land["ten"], muc_tieu=land.get("muc_tieu") or f"Ôn luyện {skill} chuẩn HSK 3.0 cấp {cap}"),
            uid,
        )
        for pos, (lname, qids) in enumerate(lesson_rows + [("Kiểm tra cuối chủ đề", final_10)], start=1):
            lid = path_service.create_lesson(
                db,
                SimpleNamespace(chu_de_id=land_id, vi_tri=pos, ten=lname, muc_tieu=None, tai_lieu_id=None),
                uid,
            )
            path_service.set_lesson_items(db, lid, [SimpleNamespace(cau_hoi_id=q) for q in qids])
            path_service.lesson_status(db, lid, "dang")
        path_service.land_status(db, land_id, "dang")
        lands_added += 1
        print(f"✓ Đã đăng Chủ đề HSK 3.0 mới: HSK {cap} ({skill}) · {land['ten']}")

    return lands_added, qs_added


# ---------------------------------------------------------------- 3. Chuẩn hóa 40 Đề thi thử HSK 3.0 & Băng Nghe MP3

def _ensure_hsk2_exam_writing_pool(db, uid: int, hsk2_id: int, nhom_map: dict[str, int], wdata: dict) -> tuple[list[int], list[int]]:
    """Tạo/lấy đủ 55 câu sap_xep và 55 câu dien_chu bật dung_thi_thu=True cho 10 đề HSK 2 chuẩn 3.0."""
    sx_ids: list[int] = []
    dc_ids: list[int] = []

    for spec in wdata["sap_xep"]:
        pieces = [str(p).strip() for p in spec["manh"] if str(p).strip()]
        joined = "".join(pieces)
        stem = " / ".join(pieces)
        existing = db.execute(
            text("SELECT id FROM cau_hoi WHERE cap_do_id = :c AND ky_nang = 'viet' AND dang = 'sap_xep' AND dung_thi_thu = 1 AND dich_nghia = :dn AND trang_thai = 'da_dang' LIMIT 1"),
            {"c": hsk2_id, "dn": spec["dich_nghia"].strip()},
        ).scalar_one_or_none()
        if existing:
            sx_ids.append(int(existing))
            continue
        acc = [str(x).strip() for x in spec["dap_an"] if str(x).strip()]
        if joined not in acc:
            acc.insert(0, joined)
        qid = create_question(
            db,
            QuestionIn(
                dang="sap_xep",
                cap_do_id=hsk2_id,
                ky_nang="viet",
                dung_on_luyen=False,
                dung_thi_thu=True,
                nguon_noi_dung="tu_soan",
                nhom_kien_thuc_id=nhom_map.get(spec["nhom"]) or next(iter(nhom_map.values())),
                noi_dung=stem,
                pinyin=spec.get("pinyin"),
                dich_nghia=spec["dich_nghia"].strip(),
                giai_thich=spec.get("giai_thich"),
                phuong_an=[{"noi_dung": p, "la_dap_an_dung": False} for p in pieces],
                dap_an_chap_nhan=acc,
            ),
            uid,
        )
        publish_question(db, qid, uid)
        sx_ids.append(qid)

    for spec in wdata["dien_chu"]:
        existing = db.execute(
            text("SELECT id FROM cau_hoi WHERE cap_do_id = :c AND ky_nang = 'viet' AND dang = 'dien_chu' AND dung_thi_thu = 1 AND noi_dung = :nd AND trang_thai = 'da_dang' LIMIT 1"),
            {"c": hsk2_id, "nd": spec["noi_dung"].strip()},
        ).scalar_one_or_none()
        if existing:
            dc_ids.append(int(existing))
            continue
        acc = [str(x).strip() for x in spec["dap_an"] if str(x).strip()]
        qid = create_question(
            db,
            QuestionIn(
                dang="dien_chu",
                cap_do_id=hsk2_id,
                ky_nang="viet",
                dung_on_luyen=False,
                dung_thi_thu=True,
                nguon_noi_dung="tu_soan",
                nhom_kien_thuc_id=nhom_map.get(spec["nhom"]) or next(iter(nhom_map.values())),
                noi_dung=spec["noi_dung"].strip(),
                pinyin=spec.get("pinyin"),
                dich_nghia=spec["dich_nghia"].strip(),
                giai_thich=spec.get("giai_thich"),
                dap_an_chap_nhan=acc,
            ),
            uid,
        )
        publish_question(db, qid, uid)
        dc_ids.append(qid)

    return sx_ids, dc_ids


def _load_exam_rows_rich(db, bo_de_id: int) -> list[dict]:
    return [
        dict(r)
        for r in db.execute(
            text("""
                SELECT i.cau_hoi_id, i.thu_tu, i.phan, i.la_cau_vi_du,
                       q.dang, q.cau_cha_id, q.loi_nghe,
                       COALESCE(q.ky_nang, p.ky_nang) AS ky_nang,
                       p.dang AS p_dang, p.loi_nghe AS p_loi_nghe
                FROM noi_dung_luyen_thi_cau_hoi i
                JOIN cau_hoi q ON q.id = i.cau_hoi_id
                LEFT JOIN cau_hoi p ON p.id = q.cau_cha_id
                WHERE i.bo_de_id = :b
                ORDER BY i.thu_tu
            """),
            {"b": bo_de_id},
        ).mappings().all()
    ]


def _pick_ex_and_scored(rows: list[dict], scored_limit: int, keep_ex: bool = True) -> list[dict]:
    exs = [r for r in rows if r["la_cau_vi_du"]] if keep_ex else []
    scored = [r for r in rows if not r["la_cau_vi_du"]][:scored_limit]
    return exs + scored


def _transform_hsk2_items(rows: list[dict], sx_slice: list[int], dc_slice: list[int]) -> list[dict]:
    """Chuyển đề HSK 2 từ (35 Nghe + 25 Đọc) sang chuẩn HSK 3.0 (25 Nghe + 25 Đọc + 10 Viết = 60 câu)."""
    out: list[dict] = []
    # Phần 1: giữ ví dụ + 5 câu tính điểm đầu
    p1 = [r for r in rows if r["phan"] == 1]
    for r in _pick_ex_and_scored(p1, 5):
        out.append({"cau_hoi_id": r["cau_hoi_id"], "phan": 1, "la_cau_vi_du": bool(r["la_cau_vi_du"])})

    # Phần 2: giữ cụm ngữ liệu đầu tiên (1 ví dụ + 5 câu tính điểm cùng cau_cha_id)
    p2 = [r for r in rows if r["phan"] == 2]
    first_parent = p2[0]["cau_cha_id"]
    p2_cluster = [r for r in p2 if r["cau_cha_id"] == first_parent]
    for r in _pick_ex_and_scored(p2_cluster, 5):
        out.append({"cau_hoi_id": r["cau_hoi_id"], "phan": 2, "la_cau_vi_du": bool(r["la_cau_vi_du"])})

    # Phần 3 (10 câu), Phần 4 (5 câu), Phần 5..8 Đọc (5+5+5+10 = 25 câu): giữ nguyên
    for ph in (3, 4, 5, 6, 7, 8):
        for r in [x for x in rows if x["phan"] == ph]:
            out.append({"cau_hoi_id": r["cau_hoi_id"], "phan": ph, "la_cau_vi_du": bool(r["la_cau_vi_du"])})

    # Phần 9: Viết sắp xếp câu (1 ví dụ + 5 câu tính điểm)
    out.append({"cau_hoi_id": sx_slice[0], "phan": 9, "la_cau_vi_du": True})
    for qid in sx_slice[1:6]:
        out.append({"cau_hoi_id": qid, "phan": 9, "la_cau_vi_du": False})

    # Phần 10: Viết điền chữ Hán theo Pinyin (1 ví dụ + 5 câu tính điểm)
    out.append({"cau_hoi_id": dc_slice[0], "phan": 10, "la_cau_vi_du": True})
    for qid in dc_slice[1:6]:
        out.append({"cau_hoi_id": qid, "phan": 10, "la_cau_vi_du": False})
    return out


def _transform_hsk3_items(rows: list[dict]) -> list[dict]:
    """Chuyển đề HSK 3 từ 80 câu (40-30-10) sang chuẩn HSK 3.0 70 câu (30 Nghe - 30 Đọc - 10 Viết)."""
    out: list[dict] = []
    # Phần 1 (10 câu) & Phần 2 (10 câu): giữ nguyên
    for ph in (1, 2):
        for r in [x for x in rows if x["phan"] == ph]:
            out.append({"cau_hoi_id": r["cau_hoi_id"], "phan": ph, "la_cau_vi_du": bool(r["la_cau_vi_du"])})

    # Phần 3 mới (10 câu): gộp 1 ví dụ + 5 câu Phần 3 cũ + 5 câu Phần 4 cũ
    p3_old = [x for x in rows if x["phan"] == 3]
    p4_old = [x for x in rows if x["phan"] == 4]
    for r in _pick_ex_and_scored(p3_old, 5, keep_ex=True) + _pick_ex_and_scored(p4_old, 5, keep_ex=False):
        out.append({"cau_hoi_id": r["cau_hoi_id"], "phan": 3, "la_cau_vi_du": bool(r["la_cau_vi_du"])})

    # Phần 5,6,7 cũ (Đọc 30 câu) -> Phần 4,5,6; Phần 8,9 cũ (Viết 10 câu) -> Phần 7,8
    remap = {5: 4, 6: 5, 7: 6, 8: 7, 9: 8}
    for old_ph, new_ph in remap.items():
        for r in [x for x in rows if x["phan"] == old_ph]:
            out.append({"cau_hoi_id": r["cau_hoi_id"], "phan": new_ph, "la_cau_vi_du": bool(r["la_cau_vi_du"])})
    return out


def _transform_hsk4_items(rows: list[dict]) -> list[dict]:
    """Chuyển đề HSK 4 từ 100 câu (45-40-15) sang chuẩn HSK 3.0 70 câu (32 Nghe - 32 Đọc - 6 Viết)."""
    out: list[dict] = []
    # Phần 1 Nghe (14 câu): 1 ví dụ + 6 câu Đúng/Sai (từ Phần 1 cũ) + 8 câu hội thoại ngắn (từ Phần 2 cũ)
    p1_old = [x for x in rows if x["phan"] == 1]
    p2_old = [x for x in rows if x["phan"] == 2]
    p1_exs = [x for x in p1_old if x["la_cau_vi_du"]][:1]
    p1_sc = [x for x in p1_old if not x["la_cau_vi_du"]][:6]
    p2_sc = [x for x in p2_old if not x["la_cau_vi_du"]][:8]
    for r in p1_exs + p1_sc + p2_sc:
        out.append({"cau_hoi_id": r["cau_hoi_id"], "phan": 1, "la_cau_vi_du": bool(r["la_cau_vi_du"])})

    # Phần 2 Nghe (18 câu): từ Phần 3 cũ lấy 1 ví dụ + 8 câu đơn hội thoại dài + trọn vẹn 5 cụm đoạn văn × 2 câu (10 câu)
    p3_old = [x for x in rows if x["phan"] == 3]
    p3_singles = [x for x in p3_old if x["cau_cha_id"] is None]
    p3_paired = [x for x in p3_old if x["cau_cha_id"] is not None]
    for r in _pick_ex_and_scored(p3_singles, 8, keep_ex=True) + p3_paired[:10]:
        out.append({"cau_hoi_id": r["cau_hoi_id"], "phan": 2, "la_cau_vi_du": bool(r["la_cau_vi_du"])})

    # Phần 3 Đọc (10 câu): trọn vẹn Phần 4 cũ (điền từ 2 cụm × 5 câu)
    for r in [x for x in rows if x["phan"] == 4]:
        out.append({"cau_hoi_id": r["cau_hoi_id"], "phan": 3, "la_cau_vi_du": bool(r["la_cau_vi_du"])})

    # Phần 4 Đọc (15 câu): 1 ví dụ + 7 câu sắp xếp đoạn (Phần 5 cũ) + 8 câu đọc đơn đầu (Phần 6 cũ)
    p5_old = [x for x in rows if x["phan"] == 5]
    p6_old = [x for x in rows if x["phan"] == 6]
    p6_singles_scored = [x for x in p6_old if x["cau_cha_id"] is None and not x["la_cau_vi_du"]]
    p6_paired_scored = [x for x in p6_old if x["cau_cha_id"] is not None and not x["la_cau_vi_du"]]
    for r in _pick_ex_and_scored(p5_old, 7, keep_ex=True) + p6_singles_scored[:8]:
        out.append({"cau_hoi_id": r["cau_hoi_id"], "phan": 4, "la_cau_vi_du": bool(r["la_cau_vi_du"])})

    # Phần 5 Đọc (7 câu): 3 câu đọc đơn tiếp theo + 2 cụm đọc dài × 2 câu = 4 câu (tổng 7 câu, giữ nguyên cụm cha-con)
    for r in p6_singles_scored[8:11] + p6_paired_scored[:4]:
        out.append({"cau_hoi_id": r["cau_hoi_id"], "phan": 5, "la_cau_vi_du": False})

    # Phần 6 Viết (5 câu): 1 ví dụ + 5 câu sắp xếp từ thành câu (từ Phần 7 cũ)
    p7_old = [x for x in rows if x["phan"] == 7]
    for r in _pick_ex_and_scored(p7_old, 5, keep_ex=True):
        out.append({"cau_hoi_id": r["cau_hoi_id"], "phan": 6, "la_cau_vi_du": bool(r["la_cau_vi_du"])})

    # Phần 7 Viết (1 câu lớn): 1 ví dụ + 1 bài nhìn tranh & từ gợi ý viết câu/đoạn (từ Phần 8 cũ)
    p8_old = [x for x in rows if x["phan"] == 8]
    for r in _pick_ex_and_scored(p8_old, 1, keep_ex=True):
        out.append({"cau_hoi_id": r["cau_hoi_id"], "phan": 7, "la_cau_vi_du": bool(r["la_cau_vi_du"])})
    return out


def _db_exam_tape_steps(level: int, rich_rows: list[dict]) -> list[tuple]:
    """Dựng kịch bản băng nghe MP3 chuẩn HSK 3.0 trực tiếp từ danh sách câu tính điểm của đề."""
    slow = level <= 2
    plays = 2 if level <= 3 else 1
    lv_zh = ZH_NUM[level]

    listen_scored = []
    q_no = 0
    for r in rich_rows:
        if r["la_cau_vi_du"]:
            continue
        q_no += 1
        if r["ky_nang"] == "nghe":
            listen_scored.append({**r, "so": q_no})

    parts_grouped: list[tuple[int, list[dict]]] = []
    for r in listen_scored:
        ph = int(r["phan"] or 1)
        if not parts_grouped or parts_grouped[-1][0] != ph:
            parts_grouped.append((ph, [r]))
        else:
            parts_grouped[-1][1].append(r)

    steps: list[tuple] = []
    greet = f"大家好！欢迎参加HSK（{lv_zh}级）模拟考试。"
    for _ in range(2 if level >= 3 else 3):
        steps.append(("line", "hoi", slow, greet, 0.8))
    intro = f"HSK（{lv_zh}级）听力考试分{ZH_NUM[len(parts_grouped)]}部分，共{len(listen_scored)}题。请大家注意，听力考试现在开始。"
    steps.append(("line", "hoi", slow, intro, 1.3))

    pause_sec = 4.5 if level <= 2 else 5.5
    alt_counter = 0

    for p_idx, (_, p_items) in enumerate(parts_grouped, start=1):
        times_zh = "每题听两次。" if plays > 1 else "每题听一次。"
        steps.append(("line", "hoi", slow, f"第{ZH_NUM[p_idx]}部分。一共{len(p_items)}个题，{times_zh}", 1.1))
        first_in_part = True
        cursor = 0
        while cursor < len(p_items):
            cur = p_items[cursor]
            if cur["cau_cha_id"] is not None:
                group = [cur]
                while (cursor + len(group) < len(p_items)
                       and p_items[cursor + len(group)]["cau_cha_id"] == cur["cau_cha_id"]):
                    group.append(p_items[cursor + len(group)])
                s_no, e_no = group[0]["so"], group[-1]["so"]
                first_in_part = False
                if cur["p_loi_nghe"]:
                    alt_counter += 1
                    steps.append(("line", "hoi", slow, f"第{s_no}到{e_no}题是根据下面一段话：", 0.8))
                    p_role = "nam" if alt_counter % 2 == 0 else "nu"
                    steps.append(("line", p_role, slow, clean_tts_text(cur["p_loi_nghe"]), 1.0))
                    for item_g in group:
                        steps.append(("line", "hoi", slow, f"第{item_g['so']}题：{clean_tts_text(item_g['loi_nghe'] or '')}", pause_sec))
                else:
                    steps.append(("line", "hoi", slow, f"现在开始第{s_no}到{e_no}题：", 0.9))
                    for item_g in group:
                        alt_counter += 1
                        steps.append(("line", "hoi", slow, f"第{item_g['so']}题。", 0.55))
                        steps.append(("dialogue", slow, plays, parse_dialogue(item_g["loi_nghe"] or "", alt_counter), pause_sec))
                cursor += len(group)
                continue

            alt_counter += 1
            lbl = f"现在开始第{cur['so']}题：" if first_in_part else f"第{cur['so']}题。"
            first_in_part = False
            steps.append(("line", "hoi", slow, lbl, 0.55))
            steps.append(("dialogue", slow, plays, parse_dialogue(cur["loi_nghe"] or "", alt_counter), pause_sec))
            cursor += 1

    steps.append(("line", "hoi", slow, "听力考试现在结束。", 1.0))
    return steps


def _synthesize_all_tapes(tape_jobs: list[tuple[int, int, str, list[tuple]]]) -> None:
    """Tổng hợp song song tất cả các câu thoại duy nhất bằng Edge Neural TTS rồi đóng gói MP3."""
    if not tape_jobs:
        return
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    cfg = current_ai_config()
    unique_utts: dict[tuple[str, bool, str], None] = {}

    for _, _, _, steps in tape_jobs:
        for st in steps:
            if st[0] == "line":
                _, role, slow, txt, _ = st
                if txt:
                    unique_utts[(role, slow, txt)] = None
            else:
                _, slow, _, turns, _ = st
                for role, txt, _ in turns:
                    if txt:
                        unique_utts[(role, slow, txt)] = None

    missing = [u for u in unique_utts if not (_cache_file(*u).is_file() and _cache_file(*u).stat().st_size > 400)]
    if missing:
        print(f"Đang tổng hợp giọng đọc Neural TTS cho {len(missing)} lượt thoại duy nhất (12 luồng bất đồng bộ)...")
        async def _batch():
            sem = asyncio.Semaphore(12)
            await asyncio.gather(*(_synth_one(sem, cfg, r, s, t) for r, s, t in missing))
        asyncio.run(_batch())

    for bo_de_id, level, rel_path, steps in tape_jobs:
        target = UPLOADS / rel_path
        target.parent.mkdir(parents=True, exist_ok=True)
        body = bytearray(silence(0.8))
        for st in steps:
            if st[0] == "line":
                _, role, slow, txt, post_gap = st
                if txt:
                    body.extend(_cache_file(role, slow, txt).read_bytes())
                body.extend(silence(post_gap))
            else:
                _, slow, plays, turns, pause_after = st
                turn_pcm = bytearray()
                for role, txt, pre_gap in turns:
                    if pre_gap > 0:
                        turn_pcm.extend(silence(pre_gap))
                    if txt:
                        turn_pcm.extend(_cache_file(role, slow, txt).read_bytes())
                for turn_idx in range(plays):
                    if turn_idx > 0:
                        body.extend(silence(2.2))
                    body.extend(turn_pcm)
                body.extend(silence(pause_after))
        mp3_bytes = encode_mp3(bytes(body))
        target.write_bytes(mp3_bytes)
        dur_min = round((len(body) / 2 / PCM_RATE) / 60, 1)
        print(f"  ✓ Băng Nghe MP3 HSK {level} (đề #{bo_de_id}): {rel_path} (~{dur_min} phút, {len(mp3_bytes)//1024} KB)")


def upgrade_all_mock_exams(db, uid: int, levels: dict[str, int], nhom_map: dict[str, int], bundle: dict) -> int:
    from cap_nhat_de_thi_thu_hsk30 import SOURCE

    if db.execute(text("SELECT 1 FROM noi_dung_luyen_thi WHERE loai='de_thi' AND trang_thai='da_dang' AND nguon IN (:source, :listening) LIMIT 1"),
                  {"source": SOURCE, "listening": "HSK 3.0 · Băng Nghe đồng bộ"}).first():
        return 0
    sx_ids, dc_ids = _ensure_hsk2_exam_writing_pool(db, uid, levels["HSK2"], nhom_map, bundle["hsk2_exam_writing"])
    db.commit()

    # Cập nhật ghi chú nguồn HSK 1 (đã đúng 20 Nghe + 20 Đọc = 40 câu · 40 phút · 200 điểm chuẩn HSK 3.0)
    db.execute(
        text("""
            UPDATE noi_dung_luyen_thi
            SET nguon = 'Chuẩn cấu trúc HSK 3.0 (40 câu · Khung 300 từ)'
            WHERE loai = 'de_thi' AND cap_do_id = :c AND trang_thai = 'da_dang'
        """),
        {"c": levels["HSK1"]},
    )
    db.commit()

    upgraded_count = 0
    tape_jobs: list[tuple[int, int, str, list[tuple]]] = []

    for lv in (2, 3, 4):
        cap_id = levels[f"HSK{lv}"]
        target_total = 60 if lv == 2 else 70
        target_minutes = 60 if lv == 2 else 85

        exams = [
            dict(r)
            for r in db.execute(
                text("""
                    SELECT b.id, b.ma_goc_id, b.phien_ban, b.ten, b.thoi_luong_phut, b.tep_audio_chung
                    FROM noi_dung_luyen_thi b
                    WHERE b.loai = 'de_thi' AND b.cap_do_id = :c AND b.trang_thai = 'da_dang'
                    ORDER BY b.ma_goc_id
                """),
                {"c": cap_id},
            ).mappings().all()
        ]

        for idx, ex in enumerate(exams):
            rich = _load_exam_rows_rich(db, int(ex["id"]))
            scored_now = [r for r in rich if not r["la_cau_vi_du"]]
            has_viet = any(r["ky_nang"] == "viet" for r in scored_now)
            rel_audio = f"exams/hsk30_lv{lv}_de{idx + 1:02d}/listening.mp3"

            # Kiểm tra nếu đề đã ở đúng chuẩn HSK 3.0 và tệp băng nghe đã tồn tại
            already_hsk30 = (
                len(scored_now) == target_total
                and int(ex["thoi_luong_phut"] or 0) == target_minutes
                and (lv > 1 and has_viet)
                and ex["tep_audio_chung"] == rel_audio
                and (UPLOADS / rel_audio).is_file()
            )
            if already_hsk30:
                continue

            if lv == 2:
                sx_slice = [sx_ids[-1 - (idx % 5)]] + sx_ids[idx * 5 : idx * 5 + 5]
                dc_slice = [dc_ids[-1 - (idx % 5)]] + dc_ids[idx * 5 : idx * 5 + 5]
                new_items = _transform_hsk2_items(rich, sx_slice, dc_slice)
                src_note = "Chuẩn cấu trúc HSK 3.0 (60 câu: 25 Nghe · 25 Đọc · 10 Viết)"
            elif lv == 3:
                new_items = _transform_hsk3_items(rich)
                src_note = "Chuẩn cấu trúc HSK 3.0 (70 câu: 30 Nghe · 30 Đọc · 10 Viết)"
            else:
                new_items = _transform_hsk4_items(rich)
                src_note = "Chuẩn cấu trúc HSK 3.0 (70 câu: 32 Nghe · 32 Đọc · 6 Viết)"

            scored_check = sum(1 for it in new_items if not it["la_cau_vi_du"])
            assert scored_check == target_total, f"Lỗi số câu HSK {lv} đề #{ex['id']}: {scored_check} != {target_total}"

            if exam_rows.has_attempts(db, int(ex["id"])):
                # Đề đã có học viên làm: tạo phiên bản 2 đúng chuẩn nghiệp vụ để giữ nguyên lịch sử phiên bản 1!
                draft_id = exam_service.create_draft_version(db, int(ex["id"]), uid)
                exam_rows.replace_items(db, draft_id, new_items)
                db.execute(
                    text("""
                        UPDATE noi_dung_luyen_thi
                        SET thoi_luong_phut = :tl, tep_audio_chung = :au, nguon = :ng, trang_thai = 'da_dang'
                        WHERE id = :id
                    """),
                    {"tl": target_minutes, "au": rel_audio, "ng": src_note, "id": draft_id},
                )
                exam_rows.set_exam_status(db, int(ex["id"]), "da_an")
                target_bo_de_id = draft_id
            else:
                target_bo_de_id = int(ex["id"])
                exam_rows.replace_items(db, target_bo_de_id, new_items)
                db.execute(
                    text("""
                        UPDATE noi_dung_luyen_thi
                        SET thoi_luong_phut = :tl, tep_audio_chung = :au, nguon = :ng
                        WHERE id = :id
                    """),
                    {"tl": target_minutes, "au": rel_audio, "ng": src_note, "id": target_bo_de_id},
                )

            db.commit()
            updated_rich = _load_exam_rows_rich(db, target_bo_de_id)
            tape_jobs.append((target_bo_de_id, lv, rel_audio, _db_exam_tape_steps(lv, updated_rich)))
            upgraded_count += 1

    _synthesize_all_tapes(tape_jobs)
    print(f"✓ Đã chuẩn hóa {upgraded_count} bộ đề thi thử sang cấu trúc HSK 3.0 kèm băng nghe MP3 khớp 100%.")
    return upgraded_count


# ---------------------------------------------------------------- 4. Học liệu PDF Đề cương HSK 3.0

HSK30_SYLLABUS_DOCS = {
    1: {
        "ten": "Đề cương Cấu trúc đề & Từ vựng chuẩn HSK 3.0 – HSK 1",
        "mo_ta": "Tổng quan khung 300 từ vựng, cấu trúc 40 câu (20 Nghe + 20 Đọc, 40 phút, thang 200 điểm) và chiến lược đạt điểm cao HSK 1 chuẩn 3.0.",
        "ky_nang": "doc",
        "bullets": [
            ("1. Điểm mới cốt lõi của HSK 1 theo chuẩn HSK 3.0 (thi chính thức từ 13/12/2026)", [
                "Thuộc Bậc Sơ cấp (Cấp 1 trong khung 3 bậc – 9 cấp quốc tế của CTI).",
                "Lượng từ vựng tích lũy tăng từ 150 từ (bản 2.0 cũ) lên 300 từ giao tiếp thiết yếu hằng ngày.",
                "Bài thi gồm 2 kỹ năng Nghe hiểu (20 câu) và Đọc hiểu (20 câu) = tổng 40 câu trong 40 phút.",
                "Thang điểm tối đa: 200 điểm (Nghe 100 + Đọc 100), đạt từ 120/200 điểm; đề thi vẫn hỗ trợ Pinyin.",
            ]),
            ("2. Cấu trúc chi tiết 8 phần của Đề thi HSK 1 (3.0)", [
                "Nghe Phần 1 (Câu 1–5): Nghe cụm từ ngắn, đối chiếu tranh và chọn Đúng / Sai.",
                "Nghe Phần 2 (Câu 6–10): Nghe câu đơn, chọn 1 bức tranh đúng trong 3 tranh A, B, C.",
                "Nghe Phần 3 (Câu 11–15): Nghe hội thoại 2 lượt lời, nối với tranh tương ứng A–F.",
                "Nghe Phần 4 (Câu 16–20): Nghe câu trần thuật và câu hỏi, chọn đáp án A, B hoặc C.",
                "Đọc Phần 1–4 (Câu 21–40): Tranh-từ Đúng/Sai (5), Đọc câu nối tranh (5), Ghép hỏi-đáp (5), Điền từ vào chỗ trống (5).",
            ]),
        ],
    },
    2: {
        "ten": "Đề cương Cấu trúc đề & Kỹ năng Viết mới chuẩn HSK 3.0 – HSK 2",
        "mo_ta": "Chi tiết thay đổi lớn nhất ở HSK 2 bản 3.0: mở rộng 500 từ vựng và chính thức bổ sung Phần thi Viết 10 câu (thang 300 điểm).",
        "ky_nang": "viet",
        "bullets": [
            ("1. Thay đổi mang tính bước ngoặt của HSK 2 bản HSK 3.0", [
                "Từ vựng tích lũy mở rộng từ 300 từ lên 500 từ thông dụng trong học tập, lịch trình, mua sắm và sức khỏe.",
                "Lần đầu tiên HSK 2 tích hợp chính thức Phần thi Viết (书写) gồm 10 câu bên cạnh Nghe (25 câu) và Đọc (25 câu).",
                "Tổng số câu: 60 câu trong 60 phút; tổng điểm tối đa 300 điểm (mỗi kỹ năng 100 điểm, đạt từ 180/300 điểm).",
            ]),
            ("2. Chiến lược chinh phục 10 câu Viết mới ở HSK 2 (3.0)", [
                "Viết Phần 1 (Câu 51–55 – Sắp xếp từ thành câu): Nắm vững công thức Chủ ngữ + Thời gian + Địa điểm (在…) + Động từ + Bổ ngữ / 了.",
                "Viết Phần 2 (Câu 56–60 – Gõ/viết chữ Hán theo Pinyin): Tập trung nhận diện chính xác chữ đồng âm (ví dụ 晴/情/请, 近/进, 完/玩, 穿/船).",
            ]),
        ],
    },
    3: {
        "ten": "Đề cương Cấu trúc đề 70 câu & Trọng tâm chuẩn HSK 3.0 – HSK 3",
        "mo_ta": "Cấu trúc đề HSK 3 tinh gọn 70 câu (30 Nghe · 30 Đọc · 10 Viết trong 85 phút) và hệ thống 1.000 từ vựng hoàn tất bậc Sơ cấp.",
        "ky_nang": "doc",
        "bullets": [
            ("1. Chuẩn đầu ra Bậc Sơ cấp — HSK 3 (Chuẩn 3.0)", [
                "Từ vựng tích lũy tăng từ 600 từ lên 1.000 từ (toàn bộ đề thi không còn in kèm Pinyin).",
                "Đề thi viết trên máy tính tinh gọn từ 80 câu xuống còn 70 câu chuẩn mực trong 85 phút (thang 300 điểm, đạt 180 điểm).",
            ]),
            ("2. Phân bổ 8 phần trong đề HSK 3 (3.0)", [
                "Nghe hiểu (30 câu, phát 2 lần): Phần 1 nối tranh (10 câu), Phần 2 phán đoán ★ Đúng/Sai (10 câu), Phần 3 hội thoại ngắn & dài chọn A/B/C (10 câu).",
                "Đọc hiểu (30 câu): Phần 1 ghép câu (10 câu), Phần 2 điền từ (10 câu), Phần 3 đọc đoạn ngắn chọn A/B/C (10 câu).",
                "Viết (10 câu): Phần 1 sắp xếp từ thành câu (5 câu câu chữ 把, câu chữ 被, bổ ngữ xu hướng), Phần 2 viết chữ Hán theo Pinyin (5 câu).",
            ]),
        ],
    },
    4: {
        "ten": "Đề cương Cấu trúc đề 70 câu & Viết ứng dụng chuẩn HSK 3.0 – HSK 4",
        "mo_ta": "Khung 2.000 từ vựng bậc Trung cấp và cấu trúc đề HSK 4 bản 3.0 mới (32 Nghe · 32 Đọc · 6 Viết trong 85 phút).",
        "ky_nang": "viet",
        "bullets": [
            ("1. Cửa ngõ Bậc Trung cấp — HSK 4 (Chuẩn 3.0)", [
                "Từ vựng tích lũy mở rộng từ 1.200 từ lên 2.000 từ bao quát môi trường đại học, công sở, văn hóa và kinh tế xã hội.",
                "Đề thi tinh gọn từ 100 câu xuống 70 câu trong 85 phút (Nghe chỉ phát 1 lần duy nhất; thang 300 điểm, đạt 180 điểm).",
            ]),
            ("2. Phân bổ 7 phần trong đề HSK 4 (3.0)", [
                "Nghe hiểu (32 câu): Phần 1 phán đoán ★ & hội thoại ngắn (14 câu), Phần 2 hội thoại dài & đoạn văn 2 câu hỏi (18 câu).",
                "Đọc hiểu (32 câu): Phần 1 chọn từ điền chỗ trống (10 câu), Phần 2 sắp xếp 3 câu A-B-C & đọc ngắn (15 câu), Phần 3 đọc hiểu chuyên sâu (7 câu).",
                "Viết (6 câu): Phần 1 hoàn thành câu ngữ pháp phức hợp (5 câu), Phần 2 nhìn tranh & từ khóa viết câu/đoạn hoàn chỉnh do AI chấm theo tiêu chí (1 bài lớn).",
            ]),
        ],
    },
}


def publish_hsk30_pdfs(db, uid: int, levels: dict[str, int]) -> None:
    out_dir = DATA_DIR / "cam_nang_hsk30"
    out_dir.mkdir(parents=True, exist_ok=True)
    for cap, spec in HSK30_SYLLABUS_DOCS.items():
        exists = db.execute(
            text("SELECT id FROM tai_lieu WHERE ten = :t AND trang_thai = 'da_dang' LIMIT 1"),
            {"t": spec["ten"]},
        ).scalar_one_or_none()
        if exists:
            continue
        pdf = StudyPdf(spec["ten"], spec["mo_ta"])
        pdf.add_cover_banner(f"Đề cương HSK 3.0 · Cấp HSK {cap}")
        for heading, items in spec["bullets"]:
            pdf.section_heading(heading)
            pdf.bullet_list(items)
        pdf_bytes = bytes(pdf.output())
        (out_dir / f"de_cuong_hsk30_cap{cap}.pdf").write_bytes(pdf_bytes)
        rel = save_document(pdf_bytes, "pdf")
        mid = material_service.create_material(
            db,
            MaterialIn(
                ten=spec["ten"],
                mo_ta=spec["mo_ta"],
                nguon=DOC_SOURCE,
                cap_do_id=levels[f"HSK{cap}"],
                ky_nang=spec["ky_nang"],
                duong_dan=rel,
            ),
            uid,
        )
        material_service.change_status(db, mid, "dang")
        print(f"✓ Đã đăng Tài liệu PDF HSK 3.0: {spec['ten']}")

    # Gắn tai_lieu_id cho mọi bài ôn luyện chưa gắn học liệu
    db.execute(text("""
        UPDATE noi_dung_luyen_thi b
        JOIN noi_dung_luyen_thi chu_de ON chu_de.ma_goc_id = b.chu_de_id AND chu_de.loai = 'chu_de'
        JOIN (
            SELECT cap_do_id, ky_nang, MAX(id) AS tl_id
            FROM tai_lieu
            WHERE trang_thai = 'da_dang' AND cap_do_id IS NOT NULL AND ky_nang IS NOT NULL
            GROUP BY cap_do_id, ky_nang
        ) tl ON tl.cap_do_id = chu_de.cap_do_id AND tl.ky_nang = chu_de.ky_nang
        SET b.tai_lieu_id = tl.tl_id
        WHERE b.loai IN ('bai', 'cuoi_chu_de') AND b.tai_lieu_id IS NULL
    """))
    db.commit()


def main() -> int:
    bundle_path = DATA_DIR / "hsk30_on_luyen_va_viet_hsk2.json"
    bundle = json.loads(bundle_path.read_text(encoding="utf-8"))

    db = SessionLocal()
    try:
        uid = int(
            db.execute(
                text("SELECT u.id FROM nguoi_dung u JOIN vai_tro v ON v.id = u.vai_tro_id WHERE v.ma = 'giang_vien' ORDER BY u.id DESC LIMIT 1")
            ).scalar_one()
        )
        levels = {m: int(i) for m, i in db.execute(text("SELECT ma, id FROM cap_do")).all()}
        nhom_map = {m: int(i) for m, i in db.execute(text("SELECT ma, id FROM chu_diem_kien_thuc")).all()}

        upgrade_levels_and_vocab(db, uid, levels)
        upgrade_practice_lands(db, uid, levels, nhom_map, bundle)
        upgrade_all_mock_exams(db, uid, levels, nhom_map, bundle)
        publish_hsk30_pdfs(db, uid, levels)
        print("\n=== HOÀN TẤT NÂNG CẤP TOÀN DIỆN HSK 3.0 (HSK 1–4) ===")
        return 0
    finally:
        db.close()


if __name__ == "__main__":
    raise SystemExit(main())
