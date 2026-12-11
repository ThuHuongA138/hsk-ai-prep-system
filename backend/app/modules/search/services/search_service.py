"""Tìm kiếm gần đúng theo chuỗi con (mục 3.2): chỉ tra từ vựng đã xuất bản (danh sách đề thi luôn rỗng để bảo mật đề).

- Một ô tìm nhận chữ Hán, pinyin (có/không thanh điệu, có/không dấu cách, ü gõ u hoặc v) hoặc nghĩa tiếng Việt
  (có/không dấu, đ = d). So khớp chuỗi con; nếu không có kết quả khớp thì thử "gần đúng" (sai 1–2 ký tự).
- Xếp hạng: khớp trọn > khớp đầu > khớp một từ > chứa chuỗi > gần đúng; cấp thấp và từ ngắn lên trước.
- Không tìm trong ngân hàng câu hỏi hay bài Ôn luyện (giữ cơ chế mở khóa theo chủ đề); không trả tài liệu.
- Dữ liệu từ vựng nạp một lần rồi giữ trong bộ nhớ 60 giây (vài nghìn dòng), không truy vấn LIKE mỗi lần gõ.
"""
import re
import threading
import time
import unicodedata

from sqlalchemy import text
from sqlalchemy.orm import Session

from app.integrations.ai import XIANG_JSON_SYSTEM_PROMPT, ai_ready, json_completion
from app.modules.practice.services.pinyin_guide import analyze_pinyin

MAX_QUERY = 40
MAX_SENTENCE = 300
MAX_WORDS = 20
CACHE_SECONDS = 60
_CJK = re.compile(r"[㐀-鿿]")
_SPLIT = re.compile(r"[,;/()（）、，；]+")
_lock = threading.Lock()
_cache = {"at": 0.0, "words": []}


def fold(value: str | None) -> str:
    """Chữ thường, bỏ dấu tiếng Việt và thanh điệu pinyin (ā→a, ǚ→u, đ→d), gom khoảng trắng."""
    value = unicodedata.normalize("NFKD", (value or "").lower().replace("đ", "d"))
    value = "".join(c for c in value if not unicodedata.combining(c))
    value = re.sub(r"[^\w㐀-鿿]+", " ", value)
    return re.sub(r"\s+", " ", value).strip()


def compact(value: str) -> str:
    return value.replace(" ", "").replace("'", "")


def distance(a: str, b: str, limit: int) -> int:
    """Khoảng cách Levenshtein, dừng sớm khi vượt limit."""
    if abs(len(a) - len(b)) > limit:
        return limit + 1
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        cur = [i]
        for j, cb in enumerate(b, 1):
            cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (ca != cb)))
        if min(cur) > limit:
            return limit + 1
        prev = cur
    return prev[-1]


def _load(db: Session) -> dict:
    with _lock:
        if time.monotonic() - _cache["at"] < CACHE_SECONDS:
            return _cache
    words = [dict(r) for r in db.execute(text("""
        SELECT t.id, t.chu_han, t.pinyin, t.nghia, t.vd_cau, t.vd_pinyin, t.vd_nghia, t.vd_audio,
               t.cap_do_id, cd.ten AS cap, cd.thu_tu AS cap_thu_tu
        FROM tu_vung t JOIN cap_do cd ON cd.id = t.cap_do_id AND cd.trang_thai = 'da_dang'
        WHERE t.trang_thai = 'xuat_ban'
    """)).mappings().all()]
    for w in words:
        w["_vi"] = fold(w["nghia"])
        w["_vi_parts"] = [fold(p) for p in _SPLIT.split(w["nghia"]) if fold(p)]
        w["_py"] = compact(fold(w["pinyin"]))
    # Bảo mật đề Thi thử (AT17, AT42): tuyệt đối không nạp hay trả danh sách đề thi trong ô tìm kiếm
    with _lock:
        _cache.update({"at": time.monotonic(), "words": words})
        return _cache


def _score_han(w: dict, q: str) -> int:
    """Chỉ so khớp trên từ mục chữ Hán (chu_han); nếu gõ cụm dài (như 你好吗) thì khớp cả các từ mục nằm trong cụm."""
    han = w["chu_han"]
    if han == q:
        return 100
    if han.startswith(q):
        return 85
    if q in han:
        return 75
    if len(q) >= 2 and han in q:
        return 60 + min(10, len(han) * 3)
    return 0


def _score_pinyin(w: dict, qc: str) -> int:
    py = w["_py"]
    if qc == py:
        return 96
    if len(qc) >= 2 and py.startswith(qc):
        return 72
    if len(qc) >= 3 and qc in py:
        return 50
    return 0


def _score_meaning(w: dict, q: str, qc: str, exact: str | None) -> int:
    """Nghĩa phải chứa trọn cụm từ khóa, tính từ đầu một tiếng: "cái" → cái bàn, cái ghế; "cái bàn" → chỉ cái bàn.
    exact: từ khóa gõ có dấu → so cả dấu, để "bàn" không ra "bằng"."""
    vi = w["_vi"]
    if exact and not re.search(r"(?:^|[\s,;(])" + re.escape(exact), w["nghia"].lower()):
        return 0
    if q == vi:
        return 98
    if q in w["_vi_parts"]:
        return 94
    if qc in (compact(p) for p in w["_vi_parts"]):
        return 90  # gõ liền không dấu cách: "maybay" = "máy bay"
    if re.search(r"(?:^|\s)" + re.escape(q) + r"(?:\s|$)", vi):
        return 80  # trùng trọn tiếng: "bàn" → "cái bàn"
    if re.search(r"(?:^|\s)" + re.escape(q), vi):
        return 60  # đang gõ dở tiếng cuối
    return 0


def _near_word(w: dict, q: str, qc: str) -> int:
    """Gần đúng: sai 1 ký tự (từ khóa ≥ 4 ký tự) hoặc 2 ký tự (≥ 7 ký tự) so với pinyin hoặc một nghĩa."""
    limit = 2 if len(qc) >= 7 else 1
    if distance(qc, w["_py"], limit) <= limit:
        return 30
    for p in w["_vi_parts"]:
        if distance(q, p, limit) <= limit:
            return 28
        words = p.split()
        n = len(q.split())
        for i in range(max(0, len(words) - n + 1)):
            if distance(q, " ".join(words[i:i + n]), limit) <= limit:
                return 22
    return 0


def search(db: Session, keyword: str) -> dict:
    raw = (keyword or "").strip()[:MAX_QUERY]
    q = fold(raw)
    if not q:
        return {"tu_khoa": raw, "tu_vung": [], "de_thi": [], "gan_dung": False}
    data = _load(db)
    db.rollback()
    cjk = bool(_CJK.search(q))
    qc = compact(q).replace("v", "u") if not cjk else q
    lowered = unicodedata.normalize("NFC", raw.lower())
    exact = lowered if not cjk and fold(lowered) != re.sub(r"\s+", " ", lowered).strip() else None  # có gõ dấu
    if cjk:
        scored = [(sc, w) for w in data["words"] if (sc := _score_han(w, q))]
    else:
        by_meaning = [(sc, w) for w in data["words"] if (sc := _score_meaning(w, q, qc, exact))]
        by_pinyin = [(sc, w) for w in data["words"] if (sc := _score_pinyin(w, qc))]
        if by_meaning:
            # Có nghĩa khớp: chỉ hiện các từ đó; thêm từ trùng khít pinyin (gõ có dấu thì phải đúng cả thanh điệu)
            # xếp sau cùng, để "cái" không lẫn với cài (菜) hay "bàn" với bāngzhù.
            seen = {w["id"] for _, w in by_meaning}
            extra = [(sc - 100, w) for sc, w in by_pinyin if sc >= 96 and w["id"] not in seen
                     and (not exact or compact(exact) == compact(w["pinyin"].lower()))]
            scored = by_meaning + extra
        else:
            scored = by_pinyin
    near = False
    if not scored and not cjk and len(qc) >= 4:
        scored = [(s, w) for w in data["words"] if (s := _near_word(w, q, qc))]
        near = bool(scored)
    scored.sort(key=lambda x: (-x[0], x[1]["cap_thu_tu"], len(x[1]["chu_han"]), x[1]["id"]))
    words = []
    for s, w in scored[:MAX_WORDS]:
        py = analyze_pinyin(w["pinyin"])
        vd_py = analyze_pinyin(w["vd_pinyin"]) if w["vd_pinyin"] else None
        words.append({
            "id": w["id"], "chu_han": w["chu_han"], "pinyin": w["pinyin"], "am_boi": py["am_boi"],
            "bien_dieu": py["bien_dieu"], "nghia": w["nghia"], "cap": w["cap"], "cap_do_id": w["cap_do_id"],
            "vd_cau": w["vd_cau"], "vd_pinyin": w["vd_pinyin"],
            "vd_am_boi": vd_py["am_boi"] if vd_py else "",
            "vd_nghia": w["vd_nghia"], "vd_audio": w["vd_audio"],
        })
    return {"tu_khoa": raw, "tu_vung": words, "de_thi": [], "gan_dung": near}


def _segment_with_vocab(text_zh: str, vocab_map: dict[str, dict]) -> list[dict]:
    """Tách từ tất định theo khớp dài nhất từ bảng từ vựng đã xuất bản (dự phòng khi chưa bật AI)."""
    max_len = min(8, max((len(k) for k in vocab_map), default=1))
    tokens: list[dict] = []
    i, n = 0, len(text_zh)
    while i < n:
        ch = text_zh[i]
        if not _CJK.match(ch):
            i += 1
            continue
        matched = None
        for length in range(min(max_len, n - i), 0, -1):
            sub = text_zh[i:i + length]
            if sub in vocab_map:
                matched = vocab_map[sub]
                i += length
                break
        if matched:
            py = analyze_pinyin(matched["pinyin"])
            tokens.append({
                "chu_han": matched["chu_han"],
                "pinyin": matched["pinyin"],
                "am_boi": py["am_boi"],
                "nghia": matched["nghia"],
                "tu_loai": matched.get("cap") or "",
            })
        else:
            tokens.append({"chu_han": ch, "pinyin": "", "am_boi": "", "nghia": "(chưa có trong từ điển HSK)", "tu_loai": ""})
            i += 1
    return tokens


def translate_sentence(db: Session, raw_text: str) -> dict:
    """Dịch nguyên câu/đoạn tiếng Trung (hoặc câu tiếng Việt sang tiếng Trung), tách từng từ
    kèm pinyin, âm đọc gợi nhớ tiếng Việt, giải thích biến điệu và ngữ pháp chính."""
    cleaned = re.sub(r"\s+", " ", (raw_text or "").strip())[:MAX_SENTENCE]
    if not cleaned:
        return {
            "van_ban_goc": "",
            "cau_tieng_trung": "",
            "pinyin": "",
            "pinyin_doc": "",
            "am_boi": "",
            "bien_dieu": [],
            "nghia_tieng_viet": "",
            "tu_tach": [],
            "ngu_phap": [],
            "nguon": "rong",
        }

    data = _load(db)
    db.rollback()
    vocab_map = {w["chu_han"]: w for w in data["words"]}
    has_cjk = bool(_CJK.search(cleaned))

    if ai_ready():
        prompt = (
            f"Văn bản người học nhập: {cleaned}\n\n"
            "Hãy dịch và phân tích ngắn gọn, dễ hiểu cho người Việt học tiếng Trung HSK 1–4:\n"
            "- Nếu là tiếng Trung: giữ nguyên câu tiếng Trung, viết đầy đủ Pinyin có dấu thanh, dịch nghĩa tiếng Việt tự nhiên.\n"
            "- Nếu là tiếng Việt hoặc Pinyin: dịch sang câu tiếng Trung tự nhiên, kèm Pinyin có dấu thanh và nghĩa tiếng Việt.\n"
            "- Tách từng từ quan trọng trong câu (chu_han, pinyin, nghia, tu_loai).\n"
            "- Nêu 1–3 điểm ngữ pháp chính dễ hiểu.\n"
            'Chỉ trả JSON đúng mẫu: '
            '{"cau_tieng_trung": "...", "pinyin": "...", "nghia_tieng_viet": "...", '
            '"tu_tach": [{"chu_han": "...", "pinyin": "...", "nghia": "...", "tu_loai": "..."}], '
            '"ngu_phap": ["..."]}'
        )
        raw_ai = json_completion(XIANG_JSON_SYSTEM_PROMPT, prompt)
        if isinstance(raw_ai, dict) and (raw_ai.get("cau_tieng_trung") or raw_ai.get("nghia_tieng_viet")):
            zh = str(raw_ai.get("cau_tieng_trung") or (cleaned if has_cjk else "")).strip()
            py_raw = str(raw_ai.get("pinyin") or "").strip()
            py_info = analyze_pinyin(py_raw)
            words_out = []
            for item in raw_ai.get("tu_tach") or []:
                if not isinstance(item, dict):
                    continue
                ch = str(item.get("chu_han") or "").strip()
                p = str(item.get("pinyin") or "").strip()
                ng = str(item.get("nghia") or "").strip()
                if not ch and not ng:
                    continue
                p_info = analyze_pinyin(p)
                words_out.append({
                    "chu_han": ch,
                    "pinyin": p,
                    "am_boi": p_info["am_boi"],
                    "nghia": ng,
                    "tu_loai": str(item.get("tu_loai") or "").strip(),
                })
            grammar = [str(g).strip() for g in (raw_ai.get("ngu_phap") or []) if str(g).strip()][:5]
            return {
                "van_ban_goc": cleaned,
                "cau_tieng_trung": zh,
                "pinyin": py_raw,
                "pinyin_doc": py_info["pinyin_doc"],
                "am_boi": py_info["am_boi"],
                "bien_dieu": py_info["bien_dieu"],
                "nghia_tieng_viet": str(raw_ai.get("nghia_tieng_viet") or "").strip(),
                "tu_tach": words_out,
                "ngu_phap": grammar,
                "nguon": "ai",
            }

    # Dự phòng tất định khi AI chưa cấu hình: tách từ dựa trên từ điển HSK đã xuất bản
    if has_cjk:
        tokens = _segment_with_vocab(cleaned, vocab_map)
        py_joined = " ".join(t["pinyin"] for t in tokens if t["pinyin"])
        py_info = analyze_pinyin(py_joined)
        meaning_parts = [t["nghia"].split(";")[0].split(",")[0].strip() for t in tokens if t["pinyin"]]
        grammar_notes = [
            "Đang phân tích nhanh theo từ điển HSK (khi bật AI sẽ dịch mượt và giải thích ngữ pháp chi tiết hơn)."
        ]
        if "吗" in cleaned:
            grammar_notes.append("Trợ từ nghi vấn «吗» (ma) đặt cuối câu để tạo câu hỏi Có/Không.")
        if "不" in cleaned or "没" in cleaned:
            grammar_notes.append("Câu có từ phủ định «不 / 没» đứng trước động từ hoặc tính từ.")
        if "了" in cleaned:
            grammar_notes.append("Trợ từ «了» (le) biểu thị hành động đã hoàn thành hoặc sự thay đổi trạng thái.")
        if "的" in cleaned:
            grammar_notes.append("Trợ từ kết cấu «的» (de) nối định ngữ đứng trước với danh từ chính đứng sau.")
        return {
            "van_ban_goc": cleaned,
            "cau_tieng_trung": cleaned,
            "pinyin": py_joined,
            "pinyin_doc": py_info["pinyin_doc"],
            "am_boi": py_info["am_boi"],
            "bien_dieu": py_info["bien_dieu"],
            "nghia_tieng_viet": " · ".join(meaning_parts) if meaning_parts else "Chưa đủ từ vựng HSK để ghép nghĩa câu này.",
            "tu_tach": tokens,
            "ngu_phap": grammar_notes,
            "nguon": "tu_dien",
        }

    return {
        "van_ban_goc": cleaned,
        "cau_tieng_trung": "",
        "pinyin": "",
        "pinyin_doc": "",
        "am_boi": "",
        "bien_dieu": [],
        "nghia_tieng_viet": "Hãy nhập câu bằng chữ Hán hoặc bật cấu hình AI để dịch câu tiếng Việt sang tiếng Trung.",
        "tu_tach": [],
        "ngu_phap": [],
        "nguon": "tu_dien",
    }
