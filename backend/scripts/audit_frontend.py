"""Kiểm tra tĩnh nhanh frontend & đồng bộ route FE↔BE (kiểu ECC static audit).

Chạy từ thư mục gốc D:\\HSK_AI:
    .\\.venv\\Scripts\\python.exe backend/scripts/audit_frontend.py

Kiểm tra:
1. Class CSS tường minh (className="...") không có selector định nghĩa trong CSS.
2. Rule CSS hàng ngang (flex-direction != column) dùng justify-content: space-between mà thiếu gap.
3. -webkit-line-clamp ngoài vùng tiêu đề thẻ được phép (chặn cắt nhận xét AI).
4. Emoji màu / ký hiệu cấm xuất hiện trong JSX.
5. Đường dẫn /api/... ở FE không khớp router BE.
"""
from __future__ import annotations

import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parents[2]
FE_SRC = ROOT / "frontend" / "src"
BE_APP = ROOT / "backend" / "app"

# Class đánh dấu ngữ nghĩa/hook cố ý không cần selector CSS riêng
MARKER_CLASS_ALLOWLIST = {
    "ae-review",
    "ae-tape",
    "ibt-lobby-page",
    "lv-ai__count",
    "lv-land",
    "ph-x",
    "rm-head__text",
    "xl-home",
    "xp-ibt-single",
    "xt-nav",
}

# Chỉ cho phép line-clamp ở tiêu đề / xem trước thẻ (bắt buộc mở xem được toàn văn khi bấm)
LINE_CLAMP_ALLOWLIST = {
    "frontend/src/features/lecturer/styles/lecturer.css": {".xg .lv-cell-title", ".lv-slot__title"},
    "frontend/src/features/study_materials/styles/materials.css": {".tl-card__title", ".tl-card__desc"},
}

FORBIDDEN_EMOJI_RE = re.compile(r"[🎉🔥💡✨🔴🟡🟢🎧📋🤖👤📚💪🎯⭐🌟🚀💬]")


def strip_css_comments(text: str) -> str:
    return re.sub(r"/\*.*?\*/", "", text, flags=re.S)


def normalize_fe_api(raw: str) -> str:
    # ${...} không đi ngay sau '/' là phần nối query string (vd: ${qs(...)}, ${query(...)}, ${trangThai ? ...})
    raw = re.sub(r"(?<!/)\$\{.*$", "", raw)
    # Chuẩn hóa tham số đường dẫn /${id} thành /{param}
    raw = re.sub(r"\$\{[^}]+\}", "{param}", raw)
    return raw.rstrip("/")


def matches_be_route(fe_path: str, be_routes: set[str]) -> bool:
    if fe_path in be_routes:
        return True
    # Hỗ trợ action động cuối path: /api/.../{id}/{action} -> khớp /api/.../{param}/dang|an|hien|...
    if fe_path.endswith("/{param}"):
        prefix = fe_path[: -len("/{param}")] + "/"
        return any(r.startswith(prefix) and "/" not in r[len(prefix):] for r in be_routes)
    return False


def audit() -> list[str]:
    issues: list[str] = []
    css_files = sorted(FE_SRC.rglob("*.css"))
    jsx_files = sorted(FE_SRC.rglob("*.jsx"))
    js_files = sorted(p for p in [*FE_SRC.rglob("*.js"), *jsx_files] if ".test." not in p.name)

    css_classes: set[str] = set()
    for p in css_files:
        txt = strip_css_comments(p.read_text(encoding="utf-8"))
        css_classes.update(re.findall(r"\.([A-Za-z_-][A-Za-z0-9_-]*)", txt))

        for m in re.finditer(r"([^{}]+)\{([^{}]+)\}", txt):
            sel = " ".join(m.group(1).split())
            body = m.group(2)
            if "space-between" in body and "gap:" not in body and "flex-direction: column" not in body:
                issues.append(f"[CSS no-gap] {p.relative_to(ROOT).as_posix()}: `{sel}` có space-between nhưng thiếu gap")
            if "line-clamp" in body:
                rel = p.relative_to(ROOT).as_posix()
                allowed = LINE_CLAMP_ALLOWLIST.get(rel, set())
                if not any(a in sel for a in allowed):
                    issues.append(f"[CSS line-clamp] {rel}: `{sel}` không nằm trong danh sách cho phép")

    for p in jsx_files:
        txt = p.read_text(encoding="utf-8")
        rel = p.relative_to(ROOT).as_posix()
        for m in re.finditer(r'className="([^"]+)"', txt):
            for cls in m.group(1).split():
                if cls not in css_classes and cls not in MARKER_CLASS_ALLOWLIST:
                    issues.append(f"[Dead CSS class] {rel}: `{cls}` không có trong file .css nào")

        for lineno, line in enumerate(txt.splitlines(), 1):
            s = line.strip()
            if s.startswith("//") or s.startswith("*"):
                continue
            if FORBIDDEN_EMOJI_RE.search(line):
                issues.append(f"[Emoji JSX] {rel}:{lineno}: {s[:90]}")

    be_routes: set[str] = set()
    for p in sorted(BE_APP.rglob("*.py")):
        txt = p.read_text(encoding="utf-8")
        prefixes: dict[str, str] = {}
        for m in re.finditer(r'(\w+)\s*=\s*APIRouter\([^)]*prefix\s*=\s*["\']([^"\']+)', txt):
            prefixes[m.group(1)] = m.group(2)
        for m in re.finditer(r'@(\w+)\.(get|post|put|patch|delete)\(\s*["\']([^"\']*)["\']', txt):
            pref = prefixes.get(m.group(1), "")
            if m.group(1) in prefixes or pref == "":
                full = "/api" + pref + m.group(3)
                norm = re.sub(r"\{[^}]+\}", "{param}", full.rstrip("/") or "/")
                be_routes.add(norm)

    for p in js_files:
        txt = re.sub(r"/\*.*?\*/", "", p.read_text(encoding="utf-8"), flags=re.S)
        txt = "\n".join(line for line in txt.splitlines() if not line.strip().startswith("//"))
        rel = p.relative_to(ROOT).as_posix()
        for m in re.finditer(r'["`](/api/[^"`?\s]+)', txt):
            norm = normalize_fe_api(m.group(1))
            if norm and not matches_be_route(norm, be_routes):
                issues.append(f"[API mismatch] {rel}: `{norm}` chưa khớp router backend")

    return issues


def main() -> int:
    issues = audit()
    if issues:
        for item in issues:
            print(item)
        print(f"FAIL: {len(issues)} vấn đề phát hiện.")
        return 1
    print("OK: static frontend + API audit 0 vấn đề.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
