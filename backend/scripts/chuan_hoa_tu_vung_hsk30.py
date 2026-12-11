"""Đồng bộ kho HSK 1–4 trên MySQL cục bộ với đề cương thi HSK 3.0 (11/2025).

Mặc định chạy trên bản sao. Dùng --apply để áp dụng sau khi bản sao vượt kiểm tra.
Nguồn: https://studycli.org/wp-content/uploads/2026/04/xinban-hsk-v3-kaoshi-dagang-1219.pdf
"""

import argparse
from collections import Counter, defaultdict
import csv
from datetime import datetime
import os
from pathlib import Path
import re
from unicodedata import normalize

from dotenv import load_dotenv
import pymysql
from pymysql.cursors import DictCursor

from doi_ma_chu_de import ident, load_copy, snapshot, write_backup


ROOT = Path(__file__).resolve().parents[2]
SOURCE = Path(__file__).parent / "data" / "tu_vung_hsk30_doi_chieu.tsv"
EXPECTED = {1: 300, 2: 200, 3: 500, 4: 1000}
WORDS_PER_LESSON = 8
# Mục cùng chữ/cùng âm phải chọn nghĩa tương ứng, không gộp theo chữ Hán.
HOMOGRAPHS = {39: [33], 189: [82], 288: [111], 311: [334], 583: [660],
              587: [357, 358], 704: [486, 966]}
# ID trong bản kho đã đối chiếu, được kiểm tra dạng chữ trước khi ghép.
VARIANTS = {
    1382: 75, 83: 127, 1251: 410, 1252: 412, 1635: 756,
    242: 181, 1248: 235, 18: 248, 332: 288, 1282: 390, 646: 418, 1280: 426,
    1283: 447, 1281: 459, 114: 570, 578: 654, 140: 971, 852: 1290, 865: 1313,
    997: 1559, 1064: 1689, 1081: 1717, 1199: 1947,
}


def han_key(word):
    return re.sub(r"\s+", "", normalize("NFKC", word))


def pinyin_key(pinyin):
    return re.sub(r"[\s.'‘’ʼ·-]+", "", normalize("NFKC", pinyin).casefold())


def load_reference():
    with SOURCE.open(encoding="utf-8", newline="") as file:
        rows = list(csv.DictReader(file, delimiter="\t"))
    reference = {}
    for row in rows:
        number = int(row["muc_hsk30"])
        row["cap"] = int(row["cap"])
        row["chu_han"] = re.sub(r"\d+$", "", han_key(row["muc_goc"]))
        row["pinyin_hoc"] = row["pinyin"].split("/", 1)[0]
        reference[number] = row
    if len(rows) != 2000 or set(reference) != set(range(1, 2001)):
        raise RuntimeError("Đề cương thiếu hoặc trùng STT.")
    if Counter(row["cap"] for row in rows) != EXPECTED:
        raise RuntimeError("Số mục từng cấp không khớp đề cương.")
    return reference


def read_catalog(cur, *, lock=False):
    cur.execute("""
        SELECT id, chu_han, pinyin, nghia, cap_do_id, vd_cau, vd_pinyin, vd_nghia, vd_audio,
               muc_hsk30, nguoi_tao_id
        FROM tu_vung WHERE trang_thai = 'xuat_ban'
        ORDER BY id
    """ + (" FOR UPDATE" if lock else ""))
    catalog = defaultdict(list)
    for row in cur.fetchall():
        catalog[row["cap_do_id"]].append(row)
    return catalog


def read_attempts(cur, *, lock=False):
    cur.execute("""
        SELECT id, nguoi_dung_id, cap_do_id, ky_nang, trang_thai, vi_tri_hien_tai, nop_luc
        FROM luot_lam WHERE loai_boc_cau = 'on_ho_tro' ORDER BY id
    """ + (" FOR UPDATE" if lock else ""))
    return cur.fetchall()


def completed_lesson_contents(attempts, catalog):
    result = {}
    for row in attempts:
        if row["ky_nang"] != "tu_vung" or row["trang_thai"] not in ("dang_lam", "da_nop"):
            continue
        start = (row["vi_tri_hien_tai"] - 1) * WORDS_PER_LESSON
        cards = catalog[row["cap_do_id"]][start : start + WORDS_PER_LESSON]
        result[row["id"]] = [(w["id"], w["chu_han"], w["pinyin"], w["nghia"]) for w in cards]
    return result


def select_legacy_words(reference, words, levels, linked):
    by_form = defaultdict(list)
    for number, row in reference.items():
        by_form[han_key(row["chu_han"]), pinyin_key(row["pinyin"])].append(number)
    candidates = defaultdict(list)
    for row in words:
        key = (han_key(row["chu_han"]), pinyin_key(row["pinyin"]))
        matches = by_form[key]
        if row["id"] in HOMOGRAPHS:
            confirmed = HOMOGRAPHS[row["id"]]
            if not set(confirmed) <= set(matches):
                raise RuntimeError(f"Nghĩa đồng dạng cần đối chiếu lại cho ID {row['id']}.")
            matches = confirmed
        elif row["id"] in VARIANTS:
            number = VARIANTS[row["id"]]
            if key[0] not in {reference[number]["chu_han"], reference[number]["chu_han"].removesuffix("儿")}:
                raise RuntimeError(f"Biến thể cần đối chiếu lại cho ID {row['id']}.")
            matches = [number]
        elif len(matches) > 1:
            raise RuntimeError(f"Chưa phân biệt nghĩa của ID {row['id']}.")
        for number in matches:
            candidates[number].append(row)
    return {
        number: min(rows, key=lambda row: (row["cap_do_id"] != levels[reference[number]["cap"]],
                                           row["id"] not in linked, row["id"]))
        for number, rows in candidates.items()
    }


def install_column(conn):
    with conn.cursor() as cur:
        cur.execute("SHOW COLUMNS FROM tu_vung LIKE 'muc_hsk30'")
        if cur.fetchone():
            return False
        cur.execute("""
            ALTER TABLE tu_vung ADD COLUMN muc_hsk30 SMALLINT UNSIGNED NULL,
            DROP INDEX uq_tu_vung,
            ADD UNIQUE KEY uq_tu_vung (chu_han, pinyin, ((COALESCE(muc_hsk30, 0)))),
            ADD UNIQUE KEY uq_tu_vung_muc_hsk30 (muc_hsk30)
        """)
    return True


def verify(cur, reference, levels, before_attempts, before_contents, before_question_refs):
    catalog = read_catalog(cur)
    for cap, level_id in levels.items():
        rows = catalog[level_id]
        numbers = {n for n, row in reference.items() if row["cap"] == cap}
        if len(rows) != EXPECTED[cap] or {row["muc_hsk30"] for row in rows} != numbers:
            raise RuntimeError(f"HSK {cap}: danh mục sau đồng bộ không khớp đề cương.")
        for row in rows:
            official = reference[row["muc_hsk30"]]
            if row["chu_han"] != official["chu_han"] or pinyin_key(row["pinyin"]) != pinyin_key(official["pinyin_hoc"]) or not row["nghia"].strip():
                raise RuntimeError(f"Mục #{row['muc_hsk30']} không khớp chữ Hán, Pinyin hoặc thiếu nghĩa.")
    if read_attempts(cur) != before_attempts or completed_lesson_contents(before_attempts, catalog) != before_contents:
        raise RuntimeError("Tiến độ hoặc nội dung bài đã học bị thay đổi.")
    cur.execute("SELECT id, tu_vung_id, cap_do_id FROM cau_hoi WHERE tu_vung_id IS NOT NULL ORDER BY id")
    if cur.fetchall() != before_question_refs:
        raise RuntimeError("Liên kết từ vựng của câu hỏi bị thay đổi.")
    cur.execute("""
        SELECT COUNT(*) AS n FROM cau_hoi q JOIN tu_vung v ON v.id = q.tu_vung_id
        WHERE q.cap_do_id <> v.cap_do_id
    """)
    if cur.fetchone()["n"]:
        raise RuntimeError("Có câu hỏi tham chiếu từ khác cấp.")


def migrate(conn, reference):
    installed = install_column(conn)
    conn.begin()
    try:
        with conn.cursor(DictCursor) as cur:
            cur.execute("SELECT id, thu_tu FROM cap_do WHERE thu_tu BETWEEN 1 AND 4")
            levels = {row["thu_tu"]: row["id"] for row in cur.fetchall()}
            if set(levels) != set(EXPECTED):
                raise RuntimeError("Thiếu cấp HSK 1–4 trong CSDL.")
            catalog = read_catalog(cur, lock=True)
            words = [row for cid in levels.values() for row in catalog[cid]]
            if any(row["muc_hsk30"] is not None for row in words):
                raise RuntimeError("Kho này đã đánh số mục HSK 3.0. Không chạy đè lên dữ liệu đã chuẩn hóa.")
            attempts = read_attempts(cur, lock=True)
            lesson_contents = completed_lesson_contents(attempts, catalog)
            cur.execute("SELECT id, tu_vung_id, cap_do_id FROM cau_hoi WHERE tu_vung_id IS NOT NULL ORDER BY id")
            question_refs = cur.fetchall()
            linked = {row["tu_vung_id"] for row in question_refs}
            candidates = select_legacy_words(reference, words, levels, linked)
            stats = Counter()
            for number, official in reference.items():
                old = candidates.get(number)
                cid = levels[official["cap"]]
                meaning = official["nghia_bien_soan"] or (old and old["nghia"])
                if not meaning:
                    raise RuntimeError(f"Thiếu nghĩa tiếng Việt cho mục #{number}.")
                spelling = official["chu_han"]
                pinyin = official["pinyin_hoc"]
                split_meaning = number in {357, 358, 486, 966}
                can_reuse = old and not split_meaning and (old["cap_do_id"] == cid or old["id"] not in linked)
                if can_reuse:
                    if pinyin_key(old["pinyin"]) == pinyin_key(pinyin):
                        pinyin = old["pinyin"]
                    cur.execute("""
                        UPDATE tu_vung SET chu_han = %s, pinyin = %s, cap_do_id = %s, muc_hsk30 = %s
                        WHERE id = %s
                    """, (spelling, pinyin, cid, number, old["id"]))
                    stats["moved" if old["cap_do_id"] != cid else "retained"] += 1
                else:
                    example = [old.get(field) for field in ("vd_cau", "vd_pinyin", "vd_nghia", "vd_audio")] if old and not split_meaning else [None] * 4
                    cur.execute("""
                        INSERT INTO tu_vung (chu_han, pinyin, nghia, cap_do_id, muc_hsk30, vd_cau, vd_pinyin,
                                             vd_nghia, vd_audio, nguoi_tao_id, trang_thai)
                        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, 'xuat_ban')
                    """, (spelling, pinyin, meaning, cid, number, *example, old["nguoi_tao_id"] if old else None))
                    stats["split" if split_meaning else "copied_to_correct_level" if old else "added_missing"] += 1
            cur.execute("""
                UPDATE tu_vung v JOIN cap_do c ON c.id = v.cap_do_id
                SET v.trang_thai = 'ngung_xuat_ban'
                WHERE c.thu_tu BETWEEN 1 AND 4 AND v.trang_thai = 'xuat_ban' AND v.muc_hsk30 IS NULL
            """)
            stats["archived"] = cur.rowcount
            verify(cur, reference, levels, attempts, lesson_contents, question_refs)
            stats["study_attempts_preserved"] = len(attempts)
            stats["study_lessons_preserved"] = len(lesson_contents)
            stats["question_links_preserved"] = len(question_refs)
        conn.commit()
    except Exception:
        conn.rollback()
        if installed:
            with conn.cursor() as cur:
                cur.execute("""
                    ALTER TABLE tu_vung DROP KEY uq_tu_vung_muc_hsk30, DROP KEY uq_tu_vung,
                    DROP COLUMN muc_hsk30, ADD UNIQUE KEY uq_tu_vung (chu_han, pinyin)
                """)
        raise
    return dict(stats)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--apply", action="store_true", help="Áp dụng sau khi kiểm tra bản sao.")
    args = parser.parse_args()
    load_dotenv(ROOT / "backend" / ".env")
    host = os.getenv("DB_HOST") or "localhost"
    if host not in ("localhost", "127.0.0.1", "::1"):
        raise SystemExit("Chỉ chạy trên CSDL cục bộ.")
    source = os.environ["DB_NAME"]
    suffix = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    clone = f"hsk_vocab_verify_{suffix}"
    backup = ROOT / f"backup_truoc_chuan_hoa_hsk30_{suffix}.sql"
    reference = load_reference()
    with pymysql.connect(host=host, port=int(os.getenv("DB_PORT", "3306")), user=os.getenv("DB_USER"),
                         password=os.getenv("DB_PASSWORD"), database=source, charset="utf8mb4", connect_timeout=5) as conn:
        tables, views = snapshot(conn)
        if args.apply:
            write_backup(conn, backup, source, tables, views)
            print(f"Sao lưu {len(tables)} bảng và {len(views)} view: {backup}", flush=True)
        try:
            load_copy(conn, source, clone, tables, views)
            print("Kiểm chứng bản sao:", migrate(conn, reference), flush=True)
            if args.apply:
                conn.select_db(source)
                print("CSDL cục bộ:", migrate(conn, reference), flush=True)
        finally:
            conn.select_db(source)
            with conn.cursor() as cur:
                cur.execute(f"DROP DATABASE IF EXISTS {ident(clone)}")


if __name__ == "__main__":
    main()
