"""Đổi mã Chủ đề trên MySQL cục bộ. Chạy thử trước, dùng --apply để đổi CSDL đang dùng."""

import argparse
from datetime import datetime
import os
from pathlib import Path
import re

from dotenv import load_dotenv
import pymysql


TABLES = {
    "bo_de": "loai",
    "luot_lam": "loai_boc_cau",
    "nhat_ky_thuong": "ly_do",
}
OLD_NAMES = re.compile(r"(?<![a-zA-Z\d])thua(?![a-zA-Z\d])")
NEW_NAMES = re.compile(r"(?<![a-zA-Z\d])chu_de(?![a-zA-Z\d])")
ANALOGUES = {
    "bo_de": ("thua_id", "chu_de_id"),
    "luot_lam": ("thua_dich_id", "chu_de_dich_id"),
}


def ident(name):
    return "`" + name.replace("`", "``") + "`"


def snapshot(conn):
    tables, views = {}, {}
    with conn.cursor() as cur:
        # Không bỏ sót các đối tượng có dữ liệu phụ thuộc khi tạo bản sao.
        for statement in ("SHOW TRIGGERS", "SHOW EVENTS", "SHOW PROCEDURE STATUS WHERE Db=DATABASE()",
                          "SHOW FUNCTION STATUS WHERE Db=DATABASE()"):
            cur.execute(statement)
            if cur.fetchone():
                raise RuntimeError("CSDL có trigger, event hoặc routine. Cần sao lưu ngoài công cụ này.")
        cur.execute("START TRANSACTION WITH CONSISTENT SNAPSHOT")
        cur.execute("SHOW FULL TABLES")
        for name, kind in cur.fetchall():
            if kind == "VIEW":
                cur.execute(f"SHOW CREATE VIEW {ident(name)}")
                views[name] = cur.fetchone()[1]
                continue
            cur.execute(f"SHOW CREATE TABLE {ident(name)}")
            ddl = cur.fetchone()[1]
            # Chỉ sao lưu cột có thể INSERT; bỏ cột sinh tự động nếu có.
            cur.execute(f"SHOW FULL COLUMNS FROM {ident(name)}")
            columns = [row[0] for row in cur.fetchall() if "GENERATED" not in row[6].replace("DEFAULT_GENERATED", "")]
            projection = ", ".join(map(ident, columns))
            cur.execute(f"SELECT {projection} FROM {ident(name)}")
            tables[name] = (ddl, projection, cur.fetchall())
    conn.rollback()
    return tables, views


def write_backup(conn, path, schema, tables, views):
    with path.open("x", encoding="utf-8", newline="\n") as stream:
        stream.write(f"-- Sao lưu {schema} trước khi đổi mã Chủ đề. Chọn CSDL đích trước khi phục hồi.\n")
        stream.write("SET NAMES utf8mb4;\nSET FOREIGN_KEY_CHECKS=0;\n")
        for ddl, _, _ in tables.values():
            stream.write(ddl + ";\n")
        for name, (_, projection, rows) in tables.items():
            for row in rows:
                stream.write(f"INSERT INTO {ident(name)} ({projection}) VALUES {conn.escape(row)};\n")
        for ddl in views.values():
            stream.write(ddl + ";\n")
        stream.write("SET FOREIGN_KEY_CHECKS=1;\n")


def load_copy(conn, source, target, tables, views):
    with conn.cursor() as cur:
        cur.execute(f"CREATE DATABASE {ident(target)} CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci")
        conn.select_db(target)
        cur.execute("SET FOREIGN_KEY_CHECKS=0")
        try:
            for ddl, _, _ in tables.values():
                cur.execute(ddl)
            for name, (_, projection, rows) in tables.items():
                if rows:
                    params = ",".join(["%s"] * len(rows[0]))
                    cur.executemany(f"INSERT INTO {ident(name)} ({projection}) VALUES ({params})", rows)
            for ddl in views.values():
                cur.execute(ddl.replace(ident(source) + ".", ident(target) + "."))
            conn.commit()
        finally:
            cur.execute("SET FOREIGN_KEY_CHECKS=1")


def migrate_table(conn, name, enum_column, rename, column_names):
    table = ident(name)
    with conn.cursor() as cur:
        cur.execute(f"SHOW CREATE TABLE {table}")
        ddl = cur.fetchone()[1]
        cur.execute(f"SHOW COLUMNS FROM {table} WHERE Field = %s", (enum_column,))
        _, column_type, nullable, _, default, _ = cur.fetchone()
        enum_values = re.findall(r"'([^']+)'", column_type)
        enum_map = {value: rename(value) for value in enum_values if rename(value) != value}
        if not enum_map:
            return
        if any(value in enum_values for value in enum_map.values()):
            raise RuntimeError(f"{name} có cả mã cũ lẫn mã mới.")

        checks, foreign_keys, indexes = [], [], []
        for line in ddl.splitlines():
            line = line.strip().rstrip(",")
            if line.startswith("CONSTRAINT ") and " CHECK " in line:
                checks.append(line)
            elif line.startswith("CONSTRAINT ") and " FOREIGN KEY " in line and rename(line) != line:
                foreign_keys.append(line)
            elif line.startswith(("KEY ", "UNIQUE KEY ")) and (rename(line) != line or "((" in line):
                indexes.append(line)
        drops = (
            [f"DROP CHECK {line.split('`')[1]}" for line in checks]
            + [f"DROP FOREIGN KEY {line.split('`')[1]}" for line in foreign_keys]
            + [f"DROP INDEX {line.split('`')[1]}" for line in indexes]
        )
        if drops:
            cur.execute(f"ALTER TABLE {table} " + ", ".join(drops))

        def set_enum(values):
            tail = ("NULL" if nullable == "YES" else "NOT NULL")
            if default is not None or nullable == "YES":
                tail += " DEFAULT " + conn.escape(default)
            cur.execute(f"ALTER TABLE {table} MODIFY COLUMN {ident(enum_column)} "
                        f"ENUM({','.join(conn.escape(v) for v in values)}) {tail}")

        set_enum(enum_values + list(enum_map.values()))
        for old, new in enum_map.items():
            cur.execute(f"UPDATE {table} SET {ident(enum_column)}=%s WHERE {ident(enum_column)}=%s", (new, old))
        conn.commit()
        if column_names:
            old, new = map(ident, column_names)
            cur.execute(f"ALTER TABLE {table} RENAME COLUMN {old} TO {new}")
        set_enum([rename(value) for value in enum_values])
        additions = [f"ADD {rename(line)}" for line in indexes + foreign_keys + checks]
        if additions:
            cur.execute(f"ALTER TABLE {table} " + ", ".join(additions))


def migrate(conn, reverse=False):
    pattern, replacement = (NEW_NAMES, "thua") if reverse else (OLD_NAMES, "chu_de")
    rename = lambda value: pattern.sub(replacement, value)
    for name, enum_column in TABLES.items():
        columns = ANALOGUES.get(name)
        if reverse and columns:
            columns = columns[::-1]
        migrate_table(conn, name, enum_column, rename, columns)


def verify(conn, tables, reverse=False):
    pattern, replacement = (NEW_NAMES, "thua") if reverse else (OLD_NAMES, "chu_de")
    with conn.cursor() as cur:
        for name, (_, projection, rows) in tables.items():
            columns = [col.strip().strip("`") for col in projection.split(",")]
            type_pos = columns.index(TABLES[name]) if name in TABLES else None
            projection = pattern.sub(replacement, projection) if name in TABLES else projection
            cur.execute(f"SELECT {projection} FROM {ident(name)}")
            expected = {
                row[:type_pos] + (pattern.sub(replacement, row[type_pos]),) + row[type_pos + 1:]
                if type_pos is not None and row[type_pos] is not None else row
                for row in rows
            }
            actual = cur.fetchall()
            if len(actual) != len(rows) or set(actual) != expected:
                raise RuntimeError(f"Dữ liệu thay đổi ngoài dự kiến ở bảng {name}.")
        cur.execute("SELECT COUNT(*) FROM v_ket_qua_hien_hanh")
        cur.fetchone()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--apply", action="store_true", help="Áp dụng vào CSDL cục bộ sau khi kiểm chứng trên bản sao.")
    parser.add_argument("--reverse", action="store_true", help="Kiểm chứng hoặc áp dụng chiều đổi tên ngược lại.")
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[2]
    load_dotenv(root / "backend" / ".env")
    host = os.getenv("DB_HOST") or "localhost"
    source = os.environ["DB_NAME"]
    if host not in ("localhost", "127.0.0.1", "::1"):
        raise SystemExit("Công cụ chỉ chạy trên MySQL cục bộ.")
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    target = f"hsk_chu_de_verify_{stamp}"
    backup = root / f"backup_chu_de_{stamp}.sql"
    with pymysql.connect(host=host, port=int(os.getenv("DB_PORT", "3306")), user=os.getenv("DB_USER"),
                         password=os.getenv("DB_PASSWORD"), database=source, charset="utf8mb4", connect_timeout=5) as conn:
        conn.begin()
        tables, views = snapshot(conn)
        write_backup(conn, backup, source, tables, views)
        print(f"Bản sao lưu: {backup}", flush=True)
        load_copy(conn, source, target, tables, views)
        print(f"CSDL thử: {target}", flush=True)
        migrate(conn, args.reverse)
        verify(conn, tables, args.reverse)
        print("Bản sao đã đổi mã, đối chiếu đủ các bảng và truy vấn được view.", flush=True)
        if args.apply:
            conn.select_db(source)
            migrate(conn, args.reverse)
            verify(conn, tables, args.reverse)
            print(f"Đã đổi mã và đối chiếu dữ liệu trên {source}.", flush=True)


if __name__ == "__main__":
    main()
