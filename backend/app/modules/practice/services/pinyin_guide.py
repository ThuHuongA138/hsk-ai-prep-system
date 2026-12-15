"""Tiện ích phân tích Pinyin và biến điệu tiếng Trung."""
import re
import unicodedata

# Bản đồ nguyên âm có thanh điệu -> (nguyên âm gốc, số thanh 1..4)
_TONE_CHAR_MAP: dict[str, tuple[str, int]] = {
    "ā": ("a", 1), "á": ("a", 2), "ǎ": ("a", 3), "à": ("a", 4),
    "ē": ("e", 1), "é": ("e", 2), "ě": ("e", 3), "è": ("e", 4),
    "ī": ("i", 1), "í": ("i", 2), "ǐ": ("i", 3), "ì": ("i", 4),
    "ō": ("o", 1), "ó": ("o", 2), "ǒ": ("o", 3), "ò": ("o", 4),
    "ū": ("u", 1), "ú": ("u", 2), "ǔ": ("u", 3), "ù": ("u", 4),
    "ǖ": ("ü", 1), "ǘ": ("ü", 2), "ǚ": ("ü", 3), "ǜ": ("ü", 4),
}

_PINYIN_TONE_MARKS: dict[str, tuple[str, str, str, str, str]] = {
    "a": ("a", "ā", "á", "ǎ", "à"),
    "e": ("e", "ē", "é", "ě", "è"),
    "i": ("i", "ī", "í", "ǐ", "ì"),
    "o": ("o", "ō", "ó", "ǒ", "ò"),
    "u": ("u", "ū", "ú", "ǔ", "ù"),
    "ü": ("ü", "ǖ", "ǘ", "ǚ", "ǜ"),
}

# Thanh điệu tiếng Việt gần nhất cho 4 thanh tiếng Trung:
# Thanh 1 = ngang (0), Thanh 2 = sắc (1), Thanh 3 = hỏi (2), Thanh 4 = huyền (3), Thanh nhẹ = ngang (0)
_VI_TONE_TABLE: dict[str, tuple[str, str, str, str, str]] = {
    "a": ("a", "a", "á", "ả", "à"),
    "ă": ("ă", "ă", "ắ", "ẳ", "ằ"),
    "â": ("â", "â", "ấ", "ẩ", "ầ"),
    "e": ("e", "e", "é", "ẻ", "è"),
    "ê": ("ê", "ê", "ế", "ể", "ề"),
    "i": ("i", "i", "í", "ỉ", "ì"),
    "o": ("o", "o", "ó", "ỏ", "ò"),
    "ô": ("ô", "ô", "ố", "ổ", "ồ"),
    "ơ": ("ơ", "ơ", "ớ", "ở", "ờ"),
    "u": ("u", "u", "ú", "ủ", "ù"),
    "ư": ("ư", "ư", "ứ", "ử", "ừ"),
    "y": ("y", "y", "ý", "ỷ", "ỳ"),
}

_INITIALS = (
    "zh", "ch", "sh",
    "b", "p", "m", "f", "d", "t", "n", "l",
    "g", "k", "h", "j", "q", "x", "r", "z", "c", "s", "y", "w",
)

# Thanh mẫu tiếng Trung -> phụ âm gợi nhớ tiếng Việt
_INITIAL_VI: dict[str, str] = {
    "": "",
    "b": "p",
    "p": "ph",
    "m": "m",
    "f": "ph",
    "d": "t",
    "t": "th",
    "n": "n",
    "l": "l",
    "g": "c",
    "k": "kh",
    "h": "h",
    "j": "ch",
    "q": "tr",
    "x": "x",
    "zh": "tr",
    "ch": "tr",
    "sh": "s",
    "r": "r",
    "z": "ch",
    "c": "x",
    "s": "x",
    "y": "d",
    "w": "u",
}

# Vận mẫu tiếng Trung -> (vần gợi nhớ tiếng Việt, vị trí nguyên âm đặt dấu)
_FINAL_VI: dict[str, tuple[str, int]] = {
    "a": ("a", 0),
    "o": ("ô", 0),
    "e": ("ưa", 0),
    "i": ("i", 0),
    "u": ("u", 0),
    "ü": ("uy", 1),
    "ai": ("ai", 0),
    "ei": ("ây", 0),
    "ao": ("ao", 0),
    "ou": ("âu", 0),
    "an": ("an", 0),
    "en": ("ân", 0),
    "ang": ("ang", 0),
    "eng": ("âng", 0),
    "ong": ("ung", 0),
    "er": ("ơ", 0),
    "ia": ("ia", 0),
    "ie": ("iê", 1),
    "iao": ("iao", 1),
    "iu": ("iêu", 1),
    "iou": ("iêu", 1),
    "ian": ("iên", 1),
    "in": ("in", 0),
    "iang": ("iang", 1),
    "ing": ("ing", 0),
    "iong": ("iung", 1),
    "ua": ("oa", 1),
    "uo": ("ua", 0),
    "uai": ("oai", 1),
    "ui": ("uây", 1),
    "uei": ("uây", 1),
    "uan": ("oan", 1),
    "un": ("uân", 1),
    "uen": ("uân", 1),
    "uang": ("oang", 1),
    "ueng": ("uâng", 1),
    "üe": ("uyê", 2),
    "üan": ("uyên", 2),
    "ün": ("uyn", 1),
}

# Ngoại lệ phổ biến cho cách đọc tự nhiên hơn với người Việt
_SPECIAL_SYLLABLES: dict[str, tuple[str, int]] = {
    "zhi": ("trư", 2),
    "chi": ("trư", 2),
    "shi": ("sư", 1),
    "ri": ("rư", 1),
    "zi": ("chư", 2),
    "ci": ("xư", 1),
    "si": ("xư", 1),
    "yi": ("i", 0),
    "wu": ("u", 0),
    "yu": ("uy", 1),
    "yue": ("uyê", 2),
    "yuan": ("uyên", 2),
    "yun": ("uyn", 1),
    "ye": ("dê", 1),
    "yao": ("dao", 1),
    "you": ("dâu", 1),
    "yan": ("dên", 1),
    "yin": ("in", 0),
    "yang": ("dang", 1),
    "ying": ("ing", 0),
    "yong": ("dung", 1),
    "wo": ("uô", 1),
    "wa": ("oa", 1),
    "wai": ("oai", 1),
    "wei": ("uây", 1),
    "wan": ("oan", 1),
    "wen": ("uân", 1),
    "wang": ("oang", 1),
    "weng": ("uâng", 1),
    "de": ("tơ", 1),
    "le": ("lơ", 1),
    "ne": ("nơ", 1),
    "me": ("mơ", 1),
    "ge": ("cưa", 1),
    "he": ("hưa", 1),
    "ke": ("khưa", 2),
    "zhe": ("trưa", 2),
    "che": ("trưa", 2),
    "she": ("sưa", 1),
    "re": ("rưa", 1),
    "hen": ("hân", 1),
    "ni": ("ni", 1),
    "hao": ("hao", 1),
    "bu": ("pu", 1),
    "ma": ("ma", 1),
}

_SYLLABLE_PATTERN = re.compile(
    r"(?:zh|ch|sh|[bpmfdtnlgkhjqxrzcsyw])?"
    r"(?:iang|iong|uang|ueng|iao|iou|ian|uai|uei|uan|uen|ang|eng|ong|ing|üan|üe|ue|ün|ai|ei|ao|ou|an|en|er|ia|ie|iu|in|ua|uo|ui|un|[aoeiuü])"
    r"(?![aoeiuü])",
    re.IGNORECASE,
)


def _strip_tone(syl: str) -> tuple[str, int]:
    """Tách âm tiết Pinyin thành `(âm_không_dấu, thanh 0..4)`."""
    tone = 0
    chars: list[str] = []
    nfc = unicodedata.normalize("NFC", syl.lower().replace("v", "ü"))
    for ch in nfc:
        if ch in _TONE_CHAR_MAP:
            base, t = _TONE_CHAR_MAP[ch]
            chars.append(base)
            tone = t
        elif ch in "12345" and tone == 0:
            tone = 0 if ch == "5" else int(ch)
        elif ch.isalpha() or ch == "ü":
            chars.append(ch)
    return "".join(chars), tone


def _apply_pinyin_tone(base: str, tone: int) -> str:
    """Đặt lại dấu thanh 1..4 vào đúng nguyên âm chuẩn của Pinyin."""
    if tone <= 0:
        return base
    # Quy tắc chuẩn Pinyin: a/e luôn mang dấu; ou -> o; còn lại nguyên âm cuối cùng
    for target in ("a", "e"):
        if target in base:
            idx = base.index(target)
            return base[:idx] + _PINYIN_TONE_MARKS[target][tone] + base[idx + 1:]
    if "ou" in base:
        idx = base.index("o")
        return base[:idx] + _PINYIN_TONE_MARKS["o"][tone] + base[idx + 1:]
    for idx in range(len(base) - 1, -1, -1):
        ch = base[idx]
        if ch in _PINYIN_TONE_MARKS:
            return base[:idx] + _PINYIN_TONE_MARKS[ch][tone] + base[idx + 1:]
    return base


def _split_word_into_syllables(word: str) -> list[str]:
    """Tách một từ Pinyin ghép (vd `kèqi`, `yīdiǎn`, `Zàijiàn`) thành danh sách âm tiết giữ nguyên dấu."""
    nfc = unicodedata.normalize("NFC", word.strip())
    if not nfc:
        return []
    # Chuẩn hoá không dấu để dò ranh giới âm tiết bằng regex chuẩn Pinyin
    plain_chars: list[str] = []
    orig_chars: list[str] = []
    for ch in nfc:
        if ch == "'":
            plain_chars.append(" ")
            orig_chars.append(" ")
            continue
        low = ch.lower()
        if low in _TONE_CHAR_MAP:
            plain_chars.append(_TONE_CHAR_MAP[low][0])
            orig_chars.append(ch)
        elif low.isalpha() or low == "ü":
            plain_chars.append("ü" if low == "v" else low)
            orig_chars.append(ch)
        else:
            plain_chars.append(" ")
            orig_chars.append(" ")
    plain = "".join(plain_chars)
    orig = "".join(orig_chars)

    out: list[str] = []
    for chunk_m in re.finditer(r"\S+", plain):
        c_start, c_end = chunk_m.span()
        sub_plain = plain[c_start:c_end]
        sub_orig = orig[c_start:c_end]
        pos = 0
        matched_any = False
        while pos < len(sub_plain):
            # Greedy longest match; nếu phần dư không khớp âm tiết hợp lệ thì lùi (xử lý trường hợp n/g cuối)
            m = _SYLLABLE_PATTERN.match(sub_plain, pos)
            if not m:
                out.append(sub_orig[pos:])
                matched_any = True
                break
            end = m.end()
            if end < len(sub_plain) and sub_plain[end - 1] in ("n", "g") and sub_plain[end] in "aoeiuü":
                # Ví dụ: xian'ai hoặc fangan -> tách phụ âm n/g cho âm tiết sau
                alt_end = end - 1
                if alt_end > pos and _SYLLABLE_PATTERN.fullmatch(sub_plain[pos:alt_end]):
                    end = alt_end
            out.append(sub_orig[pos:end])
            pos = end
            matched_any = True
        if not matched_any and sub_orig:
            out.append(sub_orig)
    return out


def _syllable_to_viet(base: str, tone: int) -> str:
    """Chuyển 1 âm tiết Pinyin không dấu + số thanh (0..4) sang âm đọc gợi nhớ tiếng Việt."""
    if not base:
        return ""
    if base in _SPECIAL_SYLLABLES:
        vi_raw, mark_idx = _SPECIAL_SYLLABLES[base]
        # Một số ngoại lệ đã viết sẵn dấu hỏi như `hẩn` -> tách lại không dấu trước khi đặt thanh
        ch = vi_raw[mark_idx]
        if ch not in _VI_TONE_TABLE:
            vi_raw = "hân" if base == "hen" else vi_raw
            ch = vi_raw[mark_idx]
        return vi_raw[:mark_idx] + _VI_TONE_TABLE.get(ch, (ch,) * 5)[tone] + vi_raw[mark_idx + 1:]

    ini = ""
    for cand in _INITIALS:
        if base.startswith(cand):
            ini = cand
            break
    fin = base[len(ini):]

    # Sau j/q/x: chữ u thực chất là ü
    if ini in ("j", "q", "x") and fin.startswith("u"):
        fin = "ü" + fin[1:]

    vi_ini = _INITIAL_VI.get(ini, ini)
    # Điều chỉnh chính tả tiếng Việt: c + i/e/ê -> k
    if vi_ini == "c" and fin and fin[0] in ("i", "e"):
        vi_ini = "k"

    vi_fin, rel_idx = _FINAL_VI.get(fin, (fin, 0))
    if not vi_fin:
        return vi_ini
    idx = min(rel_idx, len(vi_fin) - 1)
    ch = vi_fin[idx]
    marked = _VI_TONE_TABLE.get(ch, (ch,) * 5)[tone]
    return vi_ini + vi_fin[:idx] + marked + vi_fin[idx + 1:]


def analyze_pinyin(pinyin: str | None) -> dict:
    """Phân tích chuỗi Pinyin:
    - Trả về `pinyin_goc`, `pinyin_doc` (đã áp dụng biến điệu), `am_boi` (đọc gợi nhớ tiếng Việt)
      và danh sách `bien_dieu` giải thích ngắn gọn vì sao đổi thanh điệu.
    """
    raw = (pinyin or "").strip()
    if not raw:
        return {"pinyin_goc": "", "pinyin_doc": "", "am_boi": "", "bien_dieu": []}

    # Giữ dấu câu cơ bản để câu dài vẫn dễ đọc
    tokens = re.findall(r"[A-Za-zāáǎàēéěèīíǐìōóǒòūúǔùǖǘǚǜüÜ']+|[.,!?;:，。！？；：]", raw)
    # Trải phẳng thành danh sách âm tiết kèm cờ đánh dấu ranh giới từ / dấu câu
    entries: list[dict] = []
    for tok in tokens:
        if re.fullmatch(r"[.,!?;:，。！？；：]", tok):
            entries.append({"punct": tok})
            continue
        syls = _split_word_into_syllables(tok)
        for idx, s in enumerate(syls):
            base, tone = _strip_tone(s)
            entries.append({
                "punct": None,
                "orig": s,
                "base": base,
                "tone": tone,
                "spoken_tone": tone,
                "word_start": idx == 0,
            })

    notes: list[str] = []
    seen_notes: set[str] = set()

    def add_note(msg: str) -> None:
        if msg not in seen_notes:
            seen_notes.add(msg)
            notes.append(msg)

    # Áp dụng 3 quy tắc biến điệu chuẩn (xét cặp âm tiết liền kề không bị ngắt bởi dấu câu)
    n = len(entries)
    for i in range(n - 1):
        cur, nxt = entries[i], entries[i + 1]
        if cur["punct"] or nxt["punct"]:
            continue
        # 1) Hai thanh 3 đứng liền nhau: 3 + 3 -> 2 + 3
        if cur["tone"] == 3 and nxt["tone"] == 3:
            cur["spoken_tone"] = 2
            spoken_cur = _apply_pinyin_tone(cur["base"], 2)
            add_note(
                f"Biến điệu thanh 3: «{cur['orig']}» + «{nxt['orig']}» đều là thanh 3 đi liền → "
                f"chữ đầu đổi sang thanh 2, đọc là «{spoken_cur} {_apply_pinyin_tone(nxt['base'], nxt['tone'])}»."
            )
        # 2) Biến điệu bù (不): trước thanh 4 đổi thành bú
        elif cur["base"] == "bu" and cur["tone"] == 4 and nxt["tone"] == 4:
            cur["spoken_tone"] = 2
            add_note(
                f"Biến điệu chữ 不 (bù): đứng trước thanh 4 «{nxt['orig']}» → đổi sang thanh 2, đọc là «bú»."
            )
        # 3) Biến điệu yī (一): trước thanh 4 đổi thành yí, trước thanh 1/2/3 đổi thành yì
        elif cur["base"] == "yi" and cur["tone"] == 1 and nxt["tone"] in (1, 2, 3, 4):
            if nxt["tone"] == 4:
                cur["spoken_tone"] = 2
                add_note(
                    f"Biến điệu chữ 一 (yī): đứng trước thanh 4 «{nxt['orig']}» → đổi sang thanh 2, đọc là «yí»."
                )
            else:
                cur["spoken_tone"] = 4
                add_note(
                    f"Biến điệu chữ 一 (yī): đứng trước thanh {nxt['tone']} «{nxt['orig']}» → đổi sang thanh 4, đọc là «yì»."
                )

    spoken_parts: list[str] = []
    viet_parts: list[str] = []
    for e in entries:
        if e["punct"]:
            if spoken_parts:
                spoken_parts[-1] += e["punct"]
            if viet_parts:
                viet_parts[-1] += e["punct"]
            continue
        sp = _apply_pinyin_tone(e["base"], e["spoken_tone"])
        vi = _syllable_to_viet(e["base"], e["spoken_tone"])
        spoken_parts.append(sp)
        viet_parts.append(vi)

    return {
        "pinyin_goc": raw,
        "pinyin_doc": " ".join(spoken_parts),
        "am_boi": " ".join(viet_parts),
        "bien_dieu": notes,
    }
