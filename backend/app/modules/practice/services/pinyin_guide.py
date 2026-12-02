"""Quy đổi Pinyin chuẩn sang âm đọc gợi nhớ tiếng Việt và giải thích biến điệu (tất định, không gọi AI).

- Dùng chung cho:
  1) Phần Học bài & Bắt đầu từ số 0 (`study_service.py`)
  2) Nâng cấp Tra cứu từ điển & Dịch nguyên câu (`search_service.py`)
- Luôn giữ nguyên pinyin gốc để người học đối chiếu cùng nút loa phát âm chuẩn.
"""
import array
import io
import math
import re
import statistics
import unicodedata
import wave
from pathlib import Path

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


_CJK_CHAR_RE = re.compile(r"[\u3400-\u9fff]")
_NUMBERED_SYL_RE = re.compile(r"([a-zA-ZüÜvV]+)([1-5])")


def numbered_to_marked_pinyin(value: str | None) -> str:
    """Chuyển chuỗi Pinyin gõ bằng chữ + số thanh (`ni3 hao3`, `ma1`, `lv3`) sang Pinyin có dấu chuẩn (`nǐ hǎo`, `mā`, `lǚ`)."""
    raw = (value or "").strip()
    if not raw:
        return ""

    def _repl(match: re.Match) -> str:
        syl = match.group(1).lower().replace("v", "ü")
        tone = int(match.group(2))
        if tone == 5:
            return syl
        return _apply_pinyin_tone(syl, tone)

    return _NUMBERED_SYL_RE.sub(_repl, raw)


def marked_to_numbered_pinyin(value: str | None) -> str:
    """Chuyển Pinyin có dấu (`nǐ hǎo`, `mā`) sang dạng gõ bàn phím chữ + số (`ni3 hao3`, `ma1`)."""
    raw = (value or "").strip()
    if not raw:
        return ""
    tokens = re.findall(r"[A-Za-zāáǎàēéěèīíǐìōóǒòūúǔùǖǘǚǜüÜ']+|[.,!?;:，。！？；：]", raw)
    out: list[str] = []
    for tok in tokens:
        if re.fullmatch(r"[.,!?;:，。！？；：]", tok):
            if out:
                out[-1] += tok
            continue
        for s in _split_word_into_syllables(tok):
            base, tone = _strip_tone(s)
            base_ascii = base.replace("ü", "v")
            out.append(f"{base_ascii}{tone}" if tone in (1, 2, 3, 4) else base_ascii)
    return " ".join(out)


def fold_pinyin_answer(value: str | None) -> str:
    """Chuẩn hóa câu trả lời Pinyin (bỏ dấu thanh, gom khoảng trắng, ü/v -> u) để so phần chữ cái."""
    marked = numbered_to_marked_pinyin(value)
    txt = unicodedata.normalize("NFKD", marked.strip().lower().replace("đ", "d").replace("ü", "u").replace("v", "u"))
    txt = "".join(c for c in txt if not unicodedata.combining(c))
    return re.sub(r"[^a-z0-9\u3400-\u9fff]+", "", txt)


def normalize_toned_pinyin(value: str | None) -> str:
    """Chuẩn hóa Pinyin GIỮ NGUYÊN thanh điệu (chấp nhận cả `ni3` lẫn `nǐ`, bỏ khoảng trắng & dấu câu)."""
    marked = unicodedata.normalize("NFC", numbered_to_marked_pinyin(value).lower())
    return re.sub(r"[^a-zāáǎàēéěèīíǐìōóǒòūúǔùǖǘǚǜü]+", "", marked)


def is_pinyin_write_correct(typed: str | None, expected_pinyin: str, expected_han: str) -> bool:
    """Kiểm tra đáp án Bước 3 Viết Pinyin:
    - Chấp nhận đúng Pinyin có dấu (`nǐ`), Pinyin số (`ni3`) hoặc chữ Hán (`你`)."""
    raw = (typed or "").strip()
    if not raw:
        return False
    if re.sub(r"\s+", "", raw) == expected_han:
        return True
    exp_toned = normalize_toned_pinyin(expected_pinyin)
    got_toned = normalize_toned_pinyin(raw)
    if exp_toned and got_toned == exp_toned:
        return True
    return False


_COMMON_WORD_GLOSSES: tuple[tuple[str, str, str], ...] = (
    ("对不起", "duìbuqǐ", "xin lỗi"),
    ("没关系", "méi guānxi", "không sao đâu"),
    ("不客气", "bù kèqi", "đừng khách sáo"),
    ("爸爸", "bàba", "bố, ba"),
    ("妈妈", "māma", "mẹ, má"),
    ("哥哥", "gēge", "anh trai"),
    ("谢谢", "xièxie", "cảm ơn"),
    ("老师", "lǎoshī", "giáo viên"),
    ("学校", "xuéxiào", "trường học"),
    ("你好", "nǐ hǎo", "xin chào"),
    ("不对", "bù duì", "không đúng"),
    ("再见", "zàijiàn", "tạm biệt"),
    ("客气", "kèqi", "khách sáo"),
    ("认识", "rènshi", "quen biết"),
    ("高兴", "gāoxìng", "vui mừng"),
    ("麻烦", "máfan", "làm phiền"),
    ("非常", "fēicháng", "vô cùng, rất"),
    ("明天", "míngtiān", "ngày mai"),
    ("一下", "yīxià", "một chút"),
    ("一点", "yīdiǎn", "một ít"),
    ("慢走", "màn zǒu", "đi cẩn thận nhé"),
    ("请坐", "qǐng zuò", "mời ngồi"),
    ("这样", "zhèyàng", "như vậy, thế này"),
    ("马上", "mǎshàng", "ngay lập tức"),
    ("担心", "dānxīn", "lo lắng"),
    ("我", "wǒ", "tôi"),
    ("你", "nǐ", "bạn"),
    ("您", "nín", "ngài / bạn (lịch sự)"),
    ("他", "tā", "anh ấy"),
    ("好", "hǎo", "tốt, khỏe / chào"),
    ("很", "hěn", "rất"),
    ("大", "dà", "to, lớn"),
    ("是", "shì", "là"),
    ("在", "zài", "ở, đang ở"),
    ("家", "jiā", "nhà"),
    ("喝", "hē", "uống"),
    ("茶", "chá", "trà"),
    ("去", "qù", "đi"),
    ("来", "lái", "đến, tới"),
    ("走", "zǒu", "đi"),
    ("见", "jiàn", "gặp"),
    ("等", "děng", "đợi, chờ"),
    ("请", "qǐng", "xin, mời"),
    ("别", "bié", "đừng"),
    ("对", "duì", "đúng"),
    ("不", "bù", "không"),
    ("吗", "ma", "không? (từ để hỏi)"),
    ("了", "le", "rồi"),
    ("一", "yī", "một"),
    ("匹", "pǐ", "con (đơn vị cho ngựa)"),
    ("马", "mǎ", "con ngựa"),
    ("骂", "mà", "mắng"),
    ("啊", "a", "à, nhé (trợ từ)"),
    ("晚", "wǎn", "muộn"),
    ("人", "rén", "người"),
    ("木", "mù", "cây, gỗ"),
    ("火", "huǒ", "lửa"),
    ("休", "xiū", "nghỉ ngơi"),
)


_SINGLE_CHAR_PINYIN: dict[str, str] = {
    han: py for han, py, _ in _COMMON_WORD_GLOSSES if len(han) == 1
}


def build_sentence_breakdown(card: dict, cards: list[dict] | None = None) -> list[str]:
    """Tạo danh sách phân tích nghĩa từng phần trong câu ví dụ để hướng dẫn lại khi học viên chọn nhầm."""
    sentence = str(card.get("vd_cau") or "").strip()
    parts: list[str] = []
    seen_han: set[str] = set()

    main_han = str(card.get("chu_han") or "").strip()
    if main_han:
        seen_han.add(main_han)
        py = str(card.get("pinyin") or "").strip()
        nghia = str(card.get("nghia") or "").strip()
        label = f"{main_han} ({py})" if py else main_han
        parts.append(f"{label} = {nghia}".strip())

    if not sentence:
        return parts

    candidates: list[tuple[str, str]] = []
    for c in cards or ():
        han = str(c.get("chu_han") or "").strip()
        if han and han != main_han:
            candidates.append((han, str(c.get("nghia") or "").strip()))
    for han, _py, meaning in _COMMON_WORD_GLOSSES:
        candidates.append((han, meaning))
    candidates.sort(key=lambda pair: len(pair[0]), reverse=True)

    remaining = sentence
    if main_han:
        remaining = remaining.replace(f"{main_han}{main_han}", " ").replace(main_han, " ")
    for han, meaning in candidates:
        if han in remaining and han not in seen_han and meaning:
            seen_han.add(han)
            parts.append(f"{han} = {meaning}")
            remaining = remaining.replace(han, " ")
        if len(parts) >= 4:
            break
    return parts


def build_sentence_breakdown_detail(card: dict, cards: list[dict] | None = None) -> list[dict[str, str]]:
    """Tách câu ví dụ Bước 2 theo đúng thứ tự đọc, kèm đủ Hán – Pinyin – Nghĩa cho từng phần."""
    sentence = str(card.get("vd_cau") or "").strip()
    main_han = str(card.get("chu_han") or "").strip()
    main_py = str(card.get("pinyin") or "").strip()
    main_nghia = str(card.get("nghia") or "").strip()

    if not sentence:
        if not main_han:
            return []
        return [{
            "nhan": "Từ chính",
            "chu": main_han,
            "pinyin": main_py,
            "am_boi": analyze_pinyin(main_py)["am_boi"] if main_py else "",
            "nghia": main_nghia,
        }]

    gloss_map: dict[str, tuple[str, str]] = {
        han: (py, meaning) for han, py, meaning in _COMMON_WORD_GLOSSES
    }
    for c in (*(cards or ()), card):
        han = str(c.get("chu_han") or "").strip()
        py = str(c.get("pinyin") or "").strip()
        meaning = str(c.get("nghia") or "").strip()
        if han and meaning and han not in gloss_map:
            gloss_map[han] = (py, meaning)

    sorted_keys = sorted(gloss_map.keys(), key=len, reverse=True)
    out: list[dict[str, str]] = []
    seen_han: set[str] = set()
    idx = 0
    while idx < len(sentence) and len(out) < 6:
        matched_han = ""
        for han in sorted_keys:
            if sentence.startswith(han, idx):
                matched_han = han
                break
        if matched_han:
            if matched_han not in seen_han:
                seen_han.add(matched_han)
                py, meaning = gloss_map[matched_han]
                out.append({
                    "nhan": f"Từ {len(out) + 1}",
                    "chu": matched_han,
                    "pinyin": py,
                    "am_boi": analyze_pinyin(py)["am_boi"] if py else "",
                    "nghia": meaning,
                })
            idx += len(matched_han)
        else:
            idx += 1

    if not out and main_han:
        out.append({
            "nhan": "Từ chính",
            "chu": main_han,
            "pinyin": main_py,
            "am_boi": analyze_pinyin(main_py)["am_boi"] if main_py else "",
            "nghia": main_nghia,
        })
    return out


_CHAR_COMPONENT_PARTS: dict[str, list[dict[str, str]]] = {
    "爸": [
        {"nhan": "Phần trên", "chu": "父", "pinyin": "fù", "y_nghia": "hình hai bàn tay người cha đang cầm đồ che chở gia đình (người cha)"},
        {"nhan": "Phần dưới", "chu": "巴", "pinyin": "bā", "y_nghia": "dáng uốn cong ngồi nghỉ, mượn âm đọc gần như «ba» trong tiếng Việt"},
    ],
    "妈": [
        {"nhan": "Bên trái", "chu": "女", "pinyin": "nǚ", "y_nghia": "hình người phụ nữ dáng mềm mại đang quỳ gối (người mẹ)"},
        {"nhan": "Bên phải", "chu": "马", "pinyin": "mǎ", "y_nghia": "hình con ngựa đang phi, mượn âm đọc gần «ma»"},
    ],
    "大": [
        {"nhan": "Hình dáng", "chu": "大", "pinyin": "dà", "y_nghia": "hình một người dang rộng hai tay và hai chân hết cỡ để diễn tả «to, lớn»"},
    ],
    "他": [
        {"nhan": "Bên trái", "chu": "亻", "pinyin": "rén", "y_nghia": "bộ nhân đứng: hình con người đang đứng bước đi"},
        {"nhan": "Bên phải", "chu": "也", "pinyin": "yě", "y_nghia": "chỉ người khác đứng bên cạnh → «anh ấy, ông ấy»"},
    ],
    "哥": [
        {"nhan": "Phần trên", "chu": "可", "pinyin": "kě", "y_nghia": "nét giống cái miệng mở ra cất tiếng gọi"},
        {"nhan": "Phần dưới", "chu": "可", "pinyin": "kě", "y_nghia": "hai tầng xếp chồng như người anh trai cả cõng em"},
    ],
    "喝": [
        {"nhan": "Bên trái", "chu": "口", "pinyin": "kǒu", "y_nghia": "hình cái miệng vuông đang mở ra (để uống)"},
        {"nhan": "Bên phải", "chu": "曷", "pinyin": "hé", "y_nghia": "gợi dáng ngẩng cổ nuốt nước và âm đọc «hē»"},
    ],
    "去": [
        {"nhan": "Phần trên", "chu": "土", "pinyin": "tǔ", "y_nghia": "hình cây cọc cắm trên mặt đất"},
        {"nhan": "Phần dưới", "chu": "厶", "pinyin": "sī", "y_nghia": "dáng người sải bước chân rời khỏi chỗ cũ để «đi»"},
    ],
    "谢": [
        {"nhan": "Bên trái", "chu": "讠", "pinyin": "yán", "y_nghia": "bộ ngôn: giống nét miệng phát ra lời nói lịch sự"},
        {"nhan": "Bên phải", "chu": "射", "pinyin": "shè", "y_nghia": "dáng bàn tay trao cây cung đi, gợi tấm lòng gửi lời «cảm ơn»"},
    ],
    "麻": [
        {"nhan": "Bên ngoài", "chu": "广", "pinyin": "guǎng", "y_nghia": "hình mái nhà lớn che phủ bên trên"},
        {"nhan": "Bên trong", "chu": "林", "pinyin": "lín", "y_nghia": "hai hình cái cây 木 ghép cạnh nhau thành bó cây gai phơi dưới mái"},
    ],
    "马": [
        {"nhan": "Hình dáng", "chu": "马", "pinyin": "mǎ", "y_nghia": "tượng hình con ngựa đang phi nước đại, nhìn thấy cổ, bờm và 4 chân"},
    ],
    "骂": [
        {"nhan": "Phần trên", "chu": "吅", "pinyin": "xuān", "y_nghia": "hình hai cái miệng vuông mở to đang lớn tiếng"},
        {"nhan": "Phần dưới", "chu": "马", "pinyin": "mǎ", "y_nghia": "hình con ngựa, mượn âm «ma» đọc dứt khoát xuống giọng"},
    ],
    "吗": [
        {"nhan": "Bên trái", "chu": "口", "pinyin": "kǒu", "y_nghia": "hình cái miệng mở tròn để cất câu hỏi"},
        {"nhan": "Bên phải", "chu": "马", "pinyin": "mǎ", "y_nghia": "mượn âm «ma» từ hình con ngựa — đặt cuối câu tạo câu hỏi"},
    ],
    "好": [
        {"nhan": "Bên trái", "chu": "女", "pinyin": "nǚ", "y_nghia": "hình người mẹ dịu dàng"},
        {"nhan": "Bên phải", "chu": "子", "pinyin": "zǐ", "y_nghia": "hình em bé giang tay — mẹ ôm con là điều «tốt đẹp, khỏe»"},
    ],
    "人": [
        {"nhan": "Hình dáng", "chu": "人", "pinyin": "rén", "y_nghia": "hình con người đang bước đi nghiêng mình, hai nét tựa hai chân sải bước"},
    ],
    "亻": [
        {"nhan": "Hình dáng", "chu": "亻", "pinyin": "rén", "y_nghia": "bộ nhân đứng: hình con người đứng thẳng nhìn sang bên"},
    ],
    "木": [
        {"nhan": "Hình dáng", "chu": "木", "pinyin": "mù", "y_nghia": "hình cái cây (bộ mộc): nét ngang là tán cành, nét thẳng là thân cây, hai nét xiên là rễ"},
    ],
    "火": [
        {"nhan": "Hình dáng", "chu": "火", "pinyin": "huǒ", "y_nghia": "hình đống lửa đang cháy: ngọn lửa vút cao ở giữa và tàn lửa bùng hai bên"},
    ],
    "休": [
        {"nhan": "Bên trái", "chu": "亻", "pinyin": "rén", "y_nghia": "hình con người đang đứng bước đi rồi dừng lại tựa lưng"},
        {"nhan": "Bên phải", "chu": "木", "pinyin": "mù", "y_nghia": "hình cái cây — người tựa lưng vào gốc cây để «nghỉ ngơi»"},
    ],
    "林": [
        {"nhan": "Bên trái", "chu": "木", "pinyin": "mù", "y_nghia": "hình cái cây thứ nhất"},
        {"nhan": "Bên phải", "chu": "木", "pinyin": "mù", "y_nghia": "thêm một cái cây nữa đứng cạnh → thành «rừng cây»"},
    ],
    "茶": [
        {"nhan": "Phần trên", "chu": "艹", "pinyin": "cǎo", "y_nghia": "hình mầm lá cỏ non mọc lên"},
        {"nhan": "Phần giữa", "chu": "人", "pinyin": "rén", "y_nghia": "hình con người giang mái tay hái lá"},
        {"nhan": "Phần dưới", "chu": "木", "pinyin": "mù", "y_nghia": "hình cái cây — người hái lá non trên cây làm «trà»"},
    ],
    "日": [
        {"nhan": "Hình dáng", "chu": "日", "pinyin": "rì", "y_nghia": "hình ông mặt trời tròn thu gọn có tia sáng ngang ở giữa"},
    ],
    "月": [
        {"nhan": "Hình dáng", "chu": "月", "pinyin": "yuè", "y_nghia": "hình vầng trăng khuyết cong cong có hai dải mây vắt ngang"},
    ],
    "明": [
        {"nhan": "Bên trái", "chu": "日", "pinyin": "rì", "y_nghia": "hình mặt trời chiếu ban ngày"},
        {"nhan": "Bên phải", "chu": "月", "pinyin": "yuè", "y_nghia": "hình mặt trăng chiếu ban đêm — cả hai hợp lại là «sáng rõ»"},
    ],
    "山": [
        {"nhan": "Hình dáng", "chu": "山", "pinyin": "shān", "y_nghia": "hình 3 ngọn núi nhấp nhô đứng liền nhau, đỉnh giữa cao nhất"},
    ],
    "水": [
        {"nhan": "Hình dáng", "chu": "水", "pinyin": "shuǐ", "y_nghia": "hình dòng nước chảy uốn lượn ở giữa cùng giọt nước bắn hai bên"},
    ],
    "口": [
        {"nhan": "Hình dáng", "chu": "口", "pinyin": "kǒu", "y_nghia": "hình cái miệng há tròn thành khung vuông"},
    ],
    "门": [
        {"nhan": "Hình dáng", "chu": "门", "pinyin": "mén", "y_nghia": "hình hai cánh cửa đứng đối xứng mở lối ra vào"},
    ],
    "心": [
        {"nhan": "Hình dáng", "chu": "心", "pinyin": "xīn", "y_nghia": "hình trái tim đặt nghiêng với các điểm nhịp đập"},
    ],
    "手": [
        {"nhan": "Hình dáng", "chu": "手", "pinyin": "shǒu", "y_nghia": "hình bàn tay xòe ngón đang nắm nhẹ"},
    ],
    "女": [
        {"nhan": "Hình dáng", "chu": "女", "pinyin": "nǚ", "y_nghia": "hình người phụ nữ dáng mềm mại đang quỳ gối"},
    ],
    "子": [
        {"nhan": "Hình dáng", "chu": "子", "pinyin": "zǐ", "y_nghia": "hình em bé quấn tã giơ hai tay nhỏ"},
    ],
    "家": [
        {"nhan": "Phần trên", "chu": "宀", "pinyin": "mián", "y_nghia": "hình mái nhà che mưa nắng"},
        {"nhan": "Phần dưới", "chu": "豕", "pinyin": "shǐ", "y_nghia": "hình chú lợn nuôi dưới mái nhà — xưa có mái ấm là «gia đình»"},
    ],
    "看": [
        {"nhan": "Phần trên", "chu": "手", "pinyin": "shǒu", "y_nghia": "hình bàn tay đưa lên che nắng trên trán"},
        {"nhan": "Phần dưới", "chu": "目", "pinyin": "mù", "y_nghia": "hình con mắt — che tay nhìn ra xa là «xem, nhìn»"},
    ],
    "男": [
        {"nhan": "Phần trên", "chu": "田", "pinyin": "tián", "y_nghia": "hình thửa ruộng chia thành 4 ô vuông"},
        {"nhan": "Phần dưới", "chu": "力", "pinyin": "lì", "y_nghia": "hình lưỡi cày và sức lực — người cày ruộng là «nam giới»"},
    ],
    "我": [
        {"nhan": "Hình dáng", "chu": "我", "pinyin": "wǒ", "y_nghia": "hình bàn tay cầm vật tự vệ, xoay lại chỉ bản thân «tôi»"},
    ],
    "你": [
        {"nhan": "Bên trái", "chu": "亻", "pinyin": "rén", "y_nghia": "hình con người đang đứng bước tới"},
        {"nhan": "Bên phải", "chu": "尔", "pinyin": "ěr", "y_nghia": "chỉ người đang đứng đối diện mình là «bạn»"},
    ],
    "在": [
        {"nhan": "Hình dáng", "chu": "在", "pinyin": "zài", "y_nghia": "hình cái cọc đóng xuống mặt đất (土) — chỉ nơi «đang ở»"},
    ],
    "是": [
        {"nhan": "Phần trên", "chu": "日", "pinyin": "rì", "y_nghia": "hình mặt trời sáng tỏ"},
        {"nhan": "Phần dưới", "chu": "疋", "pinyin": "pǐ", "y_nghia": "bước chân đi ngay thẳng dưới ánh sáng → «đúng là / là»"},
    ],
    "老": [
        {"nhan": "Hình dáng", "chu": "老", "pinyin": "lǎo", "y_nghia": "hình người lớn tuổi chống cây gậy đi khom lưng"},
    ],
    "师": [
        {"nhan": "Hình dáng", "chu": "师", "pinyin": "shī", "y_nghia": "bên trái gợi hàng ngũ, bên phải giống dải khăn trang nghiêm của «thầy cô»"},
    ],
    "学": [
        {"nhan": "Hình dáng", "chu": "学", "pinyin": "xué", "y_nghia": "hai tay truyền chữ qua mái nhà (冖) xuống em bé (子) ngồi dưới → «học»"},
    ],
    "校": [
        {"nhan": "Bên trái", "chu": "木", "pinyin": "mù", "y_nghia": "hình cái cây / lớp học dựng bằng gỗ"},
        {"nhan": "Bên phải", "chu": "交", "pinyin": "jiāo", "y_nghia": "dáng người ngồi giao lưu học hỏi → «trường học»"},
    ],
    "你好": [
        {"nhan": "Chữ 1", "chu": "你", "pinyin": "nǐ", "y_nghia": "bạn"},
        {"nhan": "Chữ 2", "chu": "好", "pinyin": "hǎo", "y_nghia": "tốt, khỏe (ghép thành lời chào nhau)"},
    ],
    "很好": [
        {"nhan": "Chữ 1", "chu": "很", "pinyin": "hěn", "y_nghia": "rất (đứng trước 好 đọc thành hén)"},
        {"nhan": "Chữ 2", "chu": "好", "pinyin": "hǎo", "y_nghia": "tốt, khỏe"},
    ],
    "不对": [
        {"nhan": "Chữ 1", "chu": "不", "pinyin": "bù", "y_nghia": "không (trước thanh 4 đọc thành bú)"},
        {"nhan": "Chữ 2", "chu": "对", "pinyin": "duì", "y_nghia": "đúng"},
    ],
    "不客气": [
        {"nhan": "Chữ 1", "chu": "不", "pinyin": "bù", "y_nghia": "không (đọc bú)"},
        {"nhan": "Từ 2", "chu": "客气", "pinyin": "kèqi", "y_nghia": "khách sáo"},
    ],
    "一下": [
        {"nhan": "Chữ 1", "chu": "一", "pinyin": "yī", "y_nghia": "một nét gạch ngang = số 1 (trước thanh 4 đọc yí)"},
        {"nhan": "Chữ 2", "chu": "下", "pinyin": "xià", "y_nghia": "chỉ xuống phía dưới → một lượt, một chút"},
    ],
    "一点": [
        {"nhan": "Chữ 1", "chu": "一", "pinyin": "yī", "y_nghia": "một nét gạch ngang = số 1 (trước thanh 3 đọc yì)"},
        {"nhan": "Chữ 2", "chu": "点", "pinyin": "diǎn", "y_nghia": "chấm nhỏ như đốm lửa, chỉ «một ít»"},
    ],
    "我走啊": [
        {"nhan": "Chữ 1", "chu": "我", "pinyin": "wǒ", "y_nghia": "tôi (trước thanh 3 đọc wó)"},
        {"nhan": "Chữ 2", "chu": "走", "pinyin": "zǒu", "y_nghia": "hình người vung tay sải bước trên đất → «đi»"},
        {"nhan": "Cuối câu", "chu": "啊", "pinyin": "a", "y_nghia": "trợ từ tạo giọng thân mật"},
    ],
    "慢走": [
        {"nhan": "Chữ 1", "chu": "慢", "pinyin": "màn", "y_nghia": "chậm rãi"},
        {"nhan": "Chữ 2", "chu": "走", "pinyin": "zǒu", "y_nghia": "bước đi (chúc về đường cẩn thận)"},
    ],
    "再见": [
        {"nhan": "Chữ 1", "chu": "再", "pinyin": "zài", "y_nghia": "lại một lần nữa"},
        {"nhan": "Chữ 2", "chu": "见", "pinyin": "jiàn", "y_nghia": "hình con mắt đặt trên đôi chân → «gặp lại»"},
    ],
    "请等一下": [
        {"nhan": "Chữ 1", "chu": "请", "pinyin": "qǐng", "y_nghia": "bên trái là lời nói (讠) + xin mời (đọc qíng)"},
        {"nhan": "Chữ 2", "chu": "等", "pinyin": "děng", "y_nghia": "đợi"},
        {"nhan": "Cụm sau", "chu": "一下", "pinyin": "yīxià", "y_nghia": "một lát, một chút"},
    ],
    "别客气": [
        {"nhan": "Chữ 1", "chu": "别", "pinyin": "bié", "y_nghia": "đừng"},
        {"nhan": "Từ sau", "chu": "客气", "pinyin": "kèqi", "y_nghia": "khách sáo"},
    ],
    "对不起": [
        {"nhan": "Cụm từ", "chu": "对不起", "pinyin": "duìbuqǐ", "y_nghia": "câu xin lỗi chân thành thông dụng nhất"},
    ],
    "没关系": [
        {"nhan": "Chữ 1", "chu": "没", "pinyin": "méi", "y_nghia": "không có"},
        {"nhan": "Từ sau", "chu": "关系", "pinyin": "guānxi", "y_nghia": "vấn đề, liên quan gì"},
    ],
    "谢谢你": [
        {"nhan": "Từ đầu", "chu": "谢谢", "pinyin": "xièxie", "y_nghia": "cảm ơn (chữ thứ hai đọc nhẹ)"},
        {"nhan": "Chữ cuối", "chu": "你", "pinyin": "nǐ", "y_nghia": "bạn"},
    ],
}


def build_character_mnemonic_detail(
    chu_han: str,
    pinyin: str,
    nghia: str,
    am_boi: str = "",
    ghi_chu: str = "",
) -> dict:
    """Trả về giải thích cấu tạo chữ có đủ Hán – Pinyin – Nghĩa cho Bước 3 & tóm tắt text gọn cho Bước 5."""
    han = (chu_han or "").strip()
    py = (pinyin or "").strip()
    mean = (nghia or "").strip()
    ket_hop = f"{han} ({py}) = {mean}".strip() if han else ""

    if han in _CHAR_COMPONENT_PARTS:
        parts = [
            {
                **p,
                "am_boi": analyze_pinyin(p["pinyin"])["am_boi"] if p.get("pinyin") else "",
            }
            for p in _CHAR_COMPONENT_PARTS[han]
        ]
        joined = ", ".join(
            f"{p['nhan']}: {p['chu']} ({p['pinyin']}) = {p['y_nghia']}"
            for p in parts
        )
        return {
            "tom_tat": f"{joined}. Kết hợp lại → {ket_hop}." if parts else ket_hop,
            "cac_phan": parts,
            "ket_hop": ket_hop,
        }

    if len(han) > 1:
        parts = []
        for idx, ch in enumerate(han):
            if ch in _CHAR_COMPONENT_PARTS:
                sub_parts = _CHAR_COMPONENT_PARTS[ch]
                if len(sub_parts) == 1:
                    ch_py = sub_parts[0]["pinyin"]
                    ch_desc = sub_parts[0]["y_nghia"]
                else:
                    ch_py = _SINGLE_CHAR_PINYIN.get(ch, "")
                    ch_desc = " + ".join(f"{sp['chu']} ({sp['y_nghia']})" for sp in sub_parts)
                parts.append({
                    "nhan": f"Chữ {idx + 1}",
                    "chu": ch,
                    "pinyin": ch_py,
                    "am_boi": analyze_pinyin(ch_py)["am_boi"] if ch_py else "",
                    "y_nghia": ch_desc,
                })
        if parts:
            joined = ", ".join(f"{p['chu']} ({p['pinyin']})" if p["pinyin"] else p["chu"] for p in parts)
            return {
                "tom_tat": f"Chữ «{han}» ghép từ thành phần {joined} → {ket_hop}.",
                "cac_phan": parts,
                "ket_hop": ket_hop,
            }

    if ghi_chu and ghi_chu.strip():
        return {"tom_tat": ghi_chu.strip(), "cac_phan": [], "ket_hop": ket_hop}

    am_part = f" (đọc gần âm «{am_boi}»)" if am_boi else ""
    return {
        "tom_tat": f"Nhìn kỹ mặt chữ «{han}» kết hợp âm «{py}»{am_part} để gắn với nghĩa «{mean}» nhé.",
        "cac_phan": [],
        "ket_hop": ket_hop,
    }


def build_character_mnemonic(
    chu_han: str,
    pinyin: str,
    nghia: str,
    am_boi: str = "",
    ghi_chu: str = "",
) -> str:
    """Tạo giải thích chữ giống với gì / mẹo nhớ cấu tạo chữ Hán trực quan."""
    return build_character_mnemonic_detail(chu_han, pinyin, nghia, am_boi=am_boi, ghi_chu=ghi_chu)["tom_tat"]


_STROKE_GUIDES: dict[str, str] = {
    "爸": "8 nét. Bắt đầu từ phần trên 父 rồi viết phần dưới 巴 (trên trước dưới sau).",
    "妈": "6 nét. Viết bộ 女 bên trái trước rồi viết chữ 马 bên phải (trái trước phải sau).",
    "大": "3 nét. Viết nét ngang 一 trước, rồi đến nét phẩy 丿 và nét mác 丶.",
    "他": "5 nét. Viết bộ 亻 đứng bên trái trước rồi viết chữ 也 bên phải.",
    "哥": "10 nét. Viết phần trên 可 trước rồi viết lặp lại phần dưới 可.",
    "喝": "12 nét. Viết ô vuông 口 bên trái trước rồi viết phần 曷 bên phải.",
    "去": "5 nét. Viết phần trên 土 (ngang → sổ → ngang) rồi viết phần dưới 厶.",
    "谢": "12 nét. Viết lần lượt từ trái sang phải: bộ 讠 → phần 身 → phần 寸.",
    "麻": "11 nét. Viết mái 广 bao ngoài trước rồi viết hai chữ 木 bên trong.",
    "马": "3 nét. Viết nét gập trên → nét gập móc thân ngựa → nét ngang chốt cuối.",
    "骂": "9 nét. Viết hai ô 口 phía trên trước rồi viết chữ 马 bên dưới.",
    "吗": "6 nét. Viết bộ 口 bên trái trước rồi viết chữ 马 bên phải.",
    "好": "6 nét. Viết bộ 女 bên trái trước rồi viết chữ 子 bên phải.",
    "你": "7 nét. Viết bộ 亻 bên trái trước rồi viết phần 尔 bên phải.",
    "很": "9 nét. Viết bộ 彳 bên trái trước rồi viết phần 艮 bên phải.",
    "不": "4 nét. Viết nét ngang 一 trên cùng → nét phẩy 丿 → nét sổ 丨 → nét chấm 丶.",
    "对": "5 nét. Viết phần 又 bên trái trước rồi viết chữ 寸 bên phải.",
    "一": "1 nét ngang duy nhất từ trái sang phải.",
}


def build_stroke_guide(chu_han: str | None) -> str:
    """Tạo hướng dẫn thứ tự nét và bố cục mặt chữ dễ hình dung cho Bước 3."""
    han = (chu_han or "").strip()
    if not han:
        return ""
    if han in _STROKE_GUIDES:
        return _STROKE_GUIDES[han]
    if len(han) > 1:
        sub = [f"{ch}: {_STROKE_GUIDES[ch]}" for ch in han if ch in _STROKE_GUIDES]
        if sub:
            return f"Gồm {len(han)} chữ viết từ trái sang phải — " + sub[0]
        return f"Gồm {len(han)} chữ: viết từng chữ lần lượt từ trái sang phải, mỗi chữ theo nguyên tắc trên trước dưới sau, trái trước phải sau."
    return "Viết theo nguyên tắc chuẩn tiếng Trung: trên trước dưới sau, trái trước phải sau, nét ngang trước nét sổ."


def build_pinyin_distractors(pinyin: str | None, shift_seed: int = 0) -> list[str]:
    """Tạo 3 phương án Pinyin khác thanh điệu/âm đầu cho câu hỏi đọc âm cuối từ."""
    target = (pinyin or "").strip()
    if not target:
        return []
    tokens = re.findall(r"[A-Za-zāáǎàēéěèīíǐìōóǒòūúǔùǖǘǚǜüÜ']+|[.,!?;:，。！？；：]", target)
    syls = [s for tok in tokens if not re.fullmatch(r"[.,!?;:，。！？；：]", tok) for s in _split_word_into_syllables(tok)]
    if not syls:
        return [target]

    base0, tone0 = _strip_tone(syls[0])
    rest = " ".join(syls[1:])
    forbidden = {normalize_toned_pinyin(target), normalize_toned_pinyin(analyze_pinyin(target)["pinyin_doc"])}
    candidates: list[str] = []

    def _join(first_syl: str) -> str:
        return f"{first_syl} {rest}".strip() if rest else first_syl

    for delta in (1, 2, 3):
        alt_tone = ((max(1, tone0) - 1 + delta) % 4) + 1
        cand = _join(_apply_pinyin_tone(base0, alt_tone))
        if normalize_toned_pinyin(cand) not in forbidden and cand not in candidates:
            candidates.append(cand)

    options = [target, *candidates[:2]]
    while len(options) < 3:
        pad = _join(_apply_pinyin_tone(base0 or "ma", (len(options) % 4) + 1))
        options.append(pad if pad not in options else f"{base0} ({len(options)})")
    shift = shift_seed % len(options)
    return options[shift:] + options[:shift]


def count_verified_study_words(cards: list[dict], ket_qua_tu: list[dict] | None) -> int:
    """Đếm số từ trong bài mà học viên đã hoàn thành thật 4 bước (Nghe + Đọc + Nhìn viết + Nói)."""
    if not cards or not ket_qua_tu:
        return 0
    by_han = {str(item.get("chu_han") or "").strip(): item for item in ket_qua_tu if isinstance(item, dict)}
    passed = 0
    for c in cards:
        rec = by_han.get(c["chu_han"])
        if not rec:
            continue
        step1_ok = bool(rec.get("da_nghe")) or str(rec.get("nghe_chon") or "").strip() == c["nghia"]
        step2_ok = True if "da_doc" not in rec else bool(rec.get("da_doc"))
        typed = str(rec.get("viet_nhap") or "").strip()
        write_ok = bool(typed) and (
            is_pinyin_write_correct(typed, c["pinyin"], c["chu_han"])
            or fold_pinyin_answer(typed) == fold_pinyin_answer(c["pinyin"])
        )
        step3_ok = (bool(rec.get("da_viet")) or write_ok) if "da_viet" in rec else write_ok
        step4_ok = True if "da_noi" not in rec else bool(rec.get("da_noi"))
        if step1_ok and step2_ok and step3_ok and step4_ok:
            passed += 1
    return passed


def fallback_study_reply(question: str, ctx: dict) -> str:
    """Phản hồi AI cụ thể theo đúng bước & từ đang học, ưu tiên so sánh âm gần tiếng Việt & khẩu hình khi người học khó nghe."""
    q = unicodedata.normalize("NFKD", (question or "").lower().replace("đ", "d"))
    q = "".join(c for c in q if not unicodedata.combining(c))

    han = str(ctx.get("chu_han") or "").strip()
    py = str(ctx.get("pinyin") or "").strip()
    py_num = str(ctx.get("pinyin_so") or marked_to_numbered_pinyin(py)).strip()
    nghia = str(ctx.get("nghia") or "").strip()
    am_boi = str(ctx.get("am_boi") or "").strip()
    ghi_chu = str(ctx.get("ghi_chu") or "").strip()
    vd_cau = str(ctx.get("vd_cau") or "").strip()
    vd_py = str(ctx.get("vd_pinyin") or "").strip()
    vd_nghia = str(ctx.get("vd_nghia") or "").strip()
    buoc = int(ctx.get("buoc_so") or 0)

    analyzed = analyze_pinyin(py)
    bien_dieu = ctx.get("bien_dieu") or analyzed["bien_dieu"]
    guide_list = build_pronunciation_guide(py) if py else []
    first_guide = guide_list[0] if guide_list else None

    # Khối mẹo âm tiếng Việt + khẩu hình cụ thể giúp người mới bắt tai ngay từ lần đầu
    def _sound_tip_vi() -> str:
        tips: list[str] = []
        if am_boi:
            tips.append(f"Úi giời nghe hơi lú xíu đúng không? Chữ {han} đọc nghe gần giống chữ «{am_boi}» trong tiếng Việt đó bạn tui!")
        elif ghi_chu:
            tips.append(f"Mẹo nghe lẹ chữ {han} nè: {ghi_chu}.")

        if first_guide:
            tone_hint = first_guide.get("huong_dan_thanh") or ""
            meo_vi = first_guide.get("meo_vi") or ""
            khau_hinh = first_guide.get("khau_hinh") or ""
            if meo_vi:
                tips.append(meo_vi.rstrip(".") + ".")
            elif khau_hinh:
                tips.append(khau_hinh.rstrip(".") + ".")
            if tone_hint:
                tips.append(tone_hint.rstrip(".") + ".")
        if bien_dieu:
            tips.append(f"Chú ý pha bẻ lái nhỏ này nha: {bien_dieu[0]}")
        if not tips and han:
            tips.append(f"Chữ {han} nghĩa là «{nghia}» á, bạn nghe chậm lại vài nhịp là bắt sóng liền luôn.")
        return " ".join(tips[:3])

    if han and any(k in q for k in ("nhap", "go", "viet", "ban phim", "so thanh", "lam sao go", "dau thanh")):
        return (
            f"Chữ {han} hả? Dễ ợt nè, bạn gõ {py_num} trên bàn phím là tự nó nhảy ra «{py}» ngay tắp lự! "
            "Cứ nhớ bí kíp: Thanh 1 số 1, Thanh 2 số 2, Thanh 3 số 3, Thanh 4 số 4. Quất thử xem nha!"
        )

    if han and any(
        k in q
        for k in (
            "kho nghe",
            "khong hieu",
            "khong nghe",
            "nghe khong",
            "la tai",
            "giong tieng viet",
            "tieng viet",
            "doc",
            "phat am",
            "thanh",
            "bien dieu",
            "noi",
            "nghe",
            "sao vay",
        )
    ):
        tip = _sound_tip_vi()
        return f"{tip} Giờ bấm nghe lại chữ {han} một phát rồi nhẩm theo coi có mượt hơn không nào!"

    if han and any(k in q for k in ("nghia", "la gi", "dich", "vi du", "cau")):
        ex_part = f" Ném vô câu như {vd_cau} ({vd_py}) nghĩa là «{vd_nghia}» đó!" if vd_cau else ""
        return f"Chữ {han} ({py}) nghĩa là «{nghia}» nha bạn tui ơi!{ex_part}"

    if han:
        if buoc == 3:
            return f"Mình đang soi mặt chữ {han} ({nghia}) nè! Ngó coi hình nó giống cái gì rồi che chữ thử nhớ trong đầu nha!"
        if buoc == 2 and vd_cau:
            return f"Câu mẫu này dịch sang tiếng Việt là «{vd_nghia}» đó bạn ơi! Nghe hết câu rồi nói theo cho oách nhé!"
        if buoc == 4:
            tip = _sound_tip_vi()
            return f"Tới màn thử giọng ca vàng cho chữ {han} rồi đây! {tip}"
        tip = _sound_tip_vi()
        return f"Từ {han} nghĩa là «{nghia}» nè. {tip}"

    bai_ten = str(ctx.get("bai_ten") or "bài học này").strip()
    return f"Mình đang cày cùng bạn {bai_ten} nè! Cứ tà tà từng bước, làm ngon ơ à!"


_CJK_RUN_RE = re.compile(r"([\u3400-\u9fff]+)")
_CTRL_SPEECH_RE = re.compile(r"[\x00-\x1f\x7f]")
# Chỉ bỏ: (1) cụm Pinyin viết trong ngoặc đơn `(bà)`/`(nǐ hǎo)` để không lặp chữ Hán trước đó,
# (2) từ chứa ký tự thanh điệu đặc trưng của Pinyin (`ā ǎ ē ě ī ǐ ō ǒ ū ǔ ǖ ǘ ǚ ǜ ü`),
# (3) âm tiết Pinyin không tồn tại trong tiếng Việt (`duì`, `qù`, `xiè`, `j/w/z...`),
# tuyệt đối KHÔNG nuốt các từ tiếng Việt có dấu sắc/huyền bình thường (`làm`, `mà`, `nè`, `kéo`, `pà`, `là`...).
_PINYIN_TONE_WORD_RE = re.compile(
    r"\(\s*[A-Za-zāáǎàēéěèīíǐìōóǒòūúǔùǖǘǚǜü\s,'’\-]+\s*\)"
    r"|(?:"
    r"\b[A-Za-z]*[āǎēěīǐōǒūǔǖǘǚǜü][A-Za-zāáǎàēéěèīíǐìōóǒòūúǔùǖǘǚǜü]*"
    r"|\b[jwzq][A-Za-z]*[áàéèíìóòúù][A-Za-z]*"
    r"|\b[A-Za-z]*(?:u[ìí]|i[èé])[A-Za-z]*"
    r")"
    r"(?:\s+(?:bu|de|le|ma|ne|ba|qi|zi|ge|men|a|ya)\b)*"
)


_RADICAL_SPOKEN_VI: tuple[tuple[str, str], ...] = (
    ("亻", "nhân đứng"),
    ("讠", "ngôn"),
    ("艹", "thảo"),
    ("宀", "miên"),
    ("氵", "ba chấm thủy"),
    ("扌", "tài gẩy"),
    ("忄", "tâm đứng"),
    ("广", "mái nhà"),
    ("厶", "nét gấp"),
    ("吅", "hai cái miệng"),
    ("疋", "bộ sơ"),
)


def split_bilingual_speech_segments(raw_text: str) -> list[tuple[str, str]]:
    """Tách lời nói AI thành các đoạn xen kẽ `('vi', ...)` và `('zh', ...)`:
    - Chuyển các ký tự bộ thủ đơn lẻ (`亻`, `讠`, `艹`...) sang tên tiếng Việt để TTS không đọc lỗi im tiếng.
    - Đoạn chữ Hán (`对不起`, `你好`) -> giao cho giọng chuẩn tiếng Trung (`zh-CN`).
    - Đoạn tiếng Việt -> lọc bỏ chữ Pinyin Latin có dấu thanh để giọng Việt KHÔNG bao giờ đọc nhầm Pinyin thành tiếng Việt.
    """
    txt = re.sub(r"\s+", " ", _CTRL_SPEECH_RE.sub(" ", (raw_text or "").strip()))
    if not txt:
        return []
    for rad, spoken in _RADICAL_SPOKEN_VI:
        if rad in txt:
            txt = re.sub(rf"(?i)bộ\s*{re.escape(rad)}(?:\s+đứng)?\s*", f"bộ {spoken} ", txt)
            txt = txt.replace(rad, f" bộ {spoken} ")
    txt = re.sub(r"\s+", " ", txt).strip()
    segments: list[tuple[str, str]] = []
    for part in _CJK_RUN_RE.split(txt):
        if not part:
            continue
        if _CJK_CHAR_RE.search(part):
            zh = part.strip()
            if zh:
                segments.append(("zh", zh))
        else:
            vi = _PINYIN_TONE_WORD_RE.sub(" ", part)
            vi = re.sub(r"[«»\"“”()\[\]]+", " ", vi)
            vi = re.sub(r"\s+([.,!?;:])", r"\1", vi)
            vi = re.sub(r"\s+", " ", vi).strip(" ,;:-")
            if vi and re.search(r"[A-Za-zÀ-ỹ0-9]", vi):
                segments.append(("vi", vi))
    return segments


def build_conversational_tts_text(segments: list[tuple[str, str]]) -> str:
    """Ghép các đoạn tiếng Việt và chữ Hán thành câu hoàn chỉnh mượt mà cho TTS hội thoại biểu cảm."""
    return " ".join(seg.strip() for _, seg in segments if seg and seg.strip())


def plan_expressive_speech_chunks(segments: list[tuple[str, str]]) -> list[tuple[str, str, str, str]]:
    """Tách đoạn nói thành các nhịp `(lang, text, rate, pitch)` tự nhiên, vừa tốc độ người học:
    - Chữ Hán (`zh`): đọc chậm rãi (`-6%`) và giữ nguyên cao độ (`+0Hz`) để không méo thanh điệu.
    - Tiếng Việt (`vi`): nhịp trò chuyện rõ ràng (`+4%..+10%`), nhấn nhá nhẹ nhàng (`+4Hz..+10Hz`)."""
    chunks: list[tuple[str, str, str, str]] = []
    cheerful_starts = (
        "tuyệt vời", "giỏi lắm", "chính xác", "chúc mừng", "bắt đầu", "hay quá", "cố lên",
        "ối giời", "úi giời", "xịn xò", "chuẩn", "đỉnh", "quá dữ", "tới công chuyện",
        "ngon lành", "lên đồ", "ăn gọn", "phá đảo", "trúng phóc", "hay dữ", "chốt đơn",
        "combo", "mở màn", "mở bát", "trùm cuối", "hít một hơi",
    )

    for lang, seg in segments:
        txt = (seg or "").strip()
        if not txt:
            continue
        if lang == "zh":
            chunks.append(("zh", txt, "-6%", "+0Hz"))
            continue

        clauses = [c.strip() for c in re.split(r"(?<=[!?.])\s+", txt) if c.strip()]
        if len(clauses) > 4:
            clauses = [*clauses[:3], " ".join(clauses[3:])]
        for clause in clauses:
            low = clause.lower()
            # Cụm "Tuyệt vời!" đứng riêng -> nhấn chậm nhẹ hào hứng, không giật cục với câu nối tiếp
            if "tuyệt vời" in low and len(clause) <= 24:
                chunks.append(("vi", clause, "-4%", "+10Hz"))
            elif clause.endswith("?"):
                chunks.append(("vi", clause, "+6%", "+8Hz"))
            elif clause.endswith("!") and (len(clause) <= 34 or any(low.startswith(k) for k in cheerful_starts)):
                chunks.append(("vi", clause, "+10%", "+8Hz"))
            elif clause.endswith("!"):
                chunks.append(("vi", clause, "+8%", "+6Hz"))
            elif any(low.startswith(k) for k in cheerful_starts):
                chunks.append(("vi", clause, "+8%", "+6Hz"))
            else:
                chunks.append(("vi", clause, "+4%", "+4Hz"))
    return chunks


def pcm16_to_wav_bytes(pcm_bytes: bytes, sample_rate: int = 24000) -> bytes:
    """Đóng gói dữ liệu PCM 16-bit mono thành tệp WAV chuẩn phát trực tiếp trên trình duyệt."""
    buf = io.BytesIO()
    with wave.open(buf, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        wf.writeframes(pcm_bytes)
    return buf.getvalue()


def _yin_f0_frame(frame: list[float], sample_rate: int, min_lag: int, max_lag: int) -> float | None:
    """Ước lượng tần số cơ bản F0 (Hz) của 1 khung tiếng nói bằng YIN CMNDF (tránh lỗi nhảy quãng tám)."""
    n = len(frame)
    w = n - max_lag
    if w < 16 or max_lag <= min_lag:
        return None
    diff = [0.0] * (max_lag + 1)
    for tau in range(1, max_lag + 1):
        s = 0.0
        for j in range(w):
            d = frame[j] - frame[j + tau]
            s += d * d
        diff[tau] = s

    cmndf = [1.0] * (max_lag + 1)
    running = 0.0
    for tau in range(1, max_lag + 1):
        running += diff[tau]
        cmndf[tau] = (diff[tau] * tau / running) if running > 1e-12 else 1.0

    best_tau = -1
    for tau in range(min_lag, max_lag):
        if cmndf[tau] < 0.24:
            while tau + 1 < max_lag and cmndf[tau + 1] < cmndf[tau]:
                tau += 1
            best_tau = tau
            break
    if best_tau < 0:
        cand = min(range(min_lag, max_lag + 1), key=lambda t: cmndf[t])
        if cmndf[cand] < 0.20:
            best_tau = cand
    if best_tau < 0:
        return None

    # Nội suy parabol quanh đáy để lấy độ chính xác dưới 1 mẫu
    refined = float(best_tau)
    if min_lag < best_tau < max_lag:
        a, b, c = cmndf[best_tau - 1], cmndf[best_tau], cmndf[best_tau + 1]
        denom = 2.0 * (a - 2.0 * b + c)
        if abs(denom) > 1e-12:
            shift = (a - c) / denom
            if -0.5 <= shift <= 0.5:
                refined += shift
    return sample_rate / refined if refined > 0 else None


def check_wav_single_syllable_tone(wav_bytes: bytes, target_pinyin: str) -> dict | None:
    """Kiểm tra trực tiếp đường cao độ vật lý (F0) từ tệp ghi âm WAV 16-bit cho từ đơn âm tiết (thanh 1–4).
    - Trả None nếu từ nhiều âm tiết, thanh nhẹ, hoặc bản ghi quá ngắn/nhiễu (không đủ chắc chắn để bác bỏ).
    - Trả `{"khop": True|False, "thanh_muc_tieu": int, "delta_st": float, "huong": str, "ly_do": str}` khi đo rõ."""
    syls = _spoken_syllables(target_pinyin)
    if len(syls) != 1:
        return None
    target_syl, expected_tone = syls[0]
    if expected_tone not in (1, 2, 3, 4) or not wav_bytes or len(wav_bytes) < 2000:
        return None

    try:
        with wave.open(io.BytesIO(wav_bytes), "rb") as wf:
            if wf.getsampwidth() != 2 or wf.getnchannels() not in (1, 2):
                return None
            sr = wf.getframerate()
            n_frames = wf.getnframes()
            if sr < 8000 or sr > 48000 or n_frames < int(sr * 0.08) or n_frames > int(sr * 12):
                return None
            raw = wf.readframes(n_frames)
            ch = wf.getnchannels()
    except Exception:
        return None

    pcm = array.array("h")
    pcm.frombytes(raw)
    if ch == 2:
        mono = [(pcm[i] + pcm[i + 1]) / 65536.0 for i in range(0, len(pcm) - 1, 2)]
    else:
        mono = [v / 32768.0 for v in pcm]

    # Hạ tốc độ mẫu về ~8kHz để YIN chạy nhanh (~5ms) mà vẫn giữ trọn dải F0 giọng nói (85–420Hz)
    decim = max(1, sr // 8000)
    eff_sr = sr // decim
    if decim > 1:
        inv = 1.0 / decim
        sig = [sum(mono[i : i + decim]) * inv for i in range(0, len(mono) - decim + 1, decim)]
    else:
        sig = mono

    win = int(eff_sr * 0.028)
    hop = max(1, int(eff_sr * 0.010))
    min_lag = max(2, int(eff_sr / 420))
    max_lag = min(win // 2, int(eff_sr / 85))
    if len(sig) < win or max_lag <= min_lag:
        return None

    frames_rms: list[tuple[int, float]] = []
    peak_rms = 0.0
    for start in range(0, len(sig) - win + 1, hop):
        seg = sig[start : start + win]
        rms = math.sqrt(sum(v * v for v in seg) / win)
        frames_rms.append((start, rms))
        if rms > peak_rms:
            peak_rms = rms
    if peak_rms < 0.008:
        return None

    rms_thresh = max(0.008, peak_rms * 0.22)
    f0_track: list[float | None] = []
    for start, rms in frames_rms:
        if rms < rms_thresh:
            f0_track.append(None)
        else:
            f0_track.append(_yin_f0_frame(sig[start : start + win], eff_sr, min_lag, max_lag))

    # Lấy đoạn hữu thanh liên tục dài nhất (cho phép tối đa 1 khung đứt nhẹ do giọng khàn ở thanh 3)
    best_run: list[float] = []
    cur_run: list[float] = []
    gap = 0
    for val in f0_track:
        if val is not None:
            cur_run.append(val)
            gap = 0
        else:
            gap += 1
            if gap > 1:
                if len(cur_run) > len(best_run):
                    best_run = cur_run
                cur_run = []
    if len(cur_run) > len(best_run):
        best_run = cur_run
    if len(best_run) < 7:
        return None

    # Lọc trung vị 3 điểm để loại gai nhảy quãng tám, quy đổi sang bán cung (semitone)
    smooth = [
        statistics.median(best_run[max(0, i - 1) : min(len(best_run), i + 2)])
        for i in range(len(best_run))
    ]
    st = [12.0 * math.log2(f / 100.0) for f in smooth if f > 0]
    if len(st) >= 9:
        st = st[1:-1]
    if len(st) < 6:
        return None

    k = max(2, len(st) // 3)
    start_st = float(statistics.median(st[:k]))
    mid_slice = st[k : len(st) - k] or st[len(st) // 2 - 1 : len(st) // 2 + 2]
    mid_st = float(statistics.median(mid_slice))
    end_st = float(statistics.median(st[-k:]))
    delta = round(end_st - start_st, 2)
    span = round(max(st) - min(st), 2)

    target_base, _ = _strip_tone(target_syl)
    alt_tone_word = lambda t: _apply_pinyin_tone(target_base, t)  # noqa: E731

    mismatch_huong = ""
    ly_do = ""
    heard_tone_guess = 0
    if expected_tone == 4:
        if delta >= 1.2:
            mismatch_huong = "len"
            heard_tone_guess = 2
            ly_do = f"Giọng của bạn vừa rồi đang kéo đi lên giống Thanh 2 («{alt_tone_word(2)}»), còn «{target_syl}» là Thanh 4 cần hạ giọng dứt khoát từ cao xuống thấp."
        elif delta > -0.7:
            mismatch_huong = "ngang"
            heard_tone_guess = 1
            ly_do = f"Giọng của bạn vừa rồi đi hơi ngang giống Thanh 1 («{alt_tone_word(1)}»), chưa hạ giọng dứt khoát xuống thấp cho Thanh 4 của «{target_syl}»."
    elif expected_tone == 2:
        if delta <= -1.2:
            mismatch_huong = "xuong"
            heard_tone_guess = 4
            ly_do = f"Giọng của bạn vừa rồi đang hạ đi xuống giống Thanh 4 («{alt_tone_word(4)}»), còn «{target_syl}» là Thanh 2 cần kéo giọng đi lên cao rõ."
        elif delta < 0.7:
            mismatch_huong = "ngang"
            heard_tone_guess = 1
            ly_do = f"Giọng của bạn vừa rồi đi hơi ngang giống Thanh 1 («{alt_tone_word(1)}»), chưa kéo giọng lên cao rõ cho Thanh 2 của «{target_syl}»."
    elif expected_tone == 1:
        if delta <= -2.5:
            mismatch_huong = "xuong"
            heard_tone_guess = 4
            ly_do = f"Giọng của bạn vừa rồi bị hạ xuống giống Thanh 4 («{alt_tone_word(4)}»), còn «{target_syl}» là Thanh 1 cần giữ cao và kéo ngang đều."
        elif delta >= 2.5:
            mismatch_huong = "len"
            heard_tone_guess = 2
            ly_do = f"Giọng của bạn vừa rồi bị kéo đi lên giống Thanh 2 («{alt_tone_word(2)}»), còn «{target_syl}» là Thanh 1 cần giữ cao và kéo ngang đều."
    elif expected_tone == 3:
        if delta >= 2.0 and mid_st >= start_st - 0.4:
            mismatch_huong = "len"
            heard_tone_guess = 2
            ly_do = f"Giọng của bạn vừa rồi đi thẳng lên giống Thanh 2 («{alt_tone_word(2)}»), chưa hạ giọng xuống thấp rồi mới luyến nhẹ lên cho Thanh 3 của «{target_syl}»."
        elif abs(delta) <= 0.8 and span <= 1.2:
            mismatch_huong = "ngang"
            heard_tone_guess = 1
            ly_do = f"Giọng của bạn vừa rồi đi ngang đều giống Thanh 1 («{alt_tone_word(1)}»), chưa hạ xuống thấp cho Thanh 3 của «{target_syl}»."

    return {
        "khop": not bool(mismatch_huong),
        "thanh_muc_tieu": expected_tone,
        "thanh_nghe_duoc": heard_tone_guess or expected_tone,
        "pinyin_nghe_duoc": alt_tone_word(heard_tone_guess) if heard_tone_guess else target_syl,
        "delta_st": delta,
        "span_st": span,
        "huong": mismatch_huong or "khop",
        "ly_do": ly_do,
    }


def enforce_gemini_tone_consistency(
    parsed: dict,
    audio: bytes,
    target_han: str,
    target_pinyin: str,
) -> dict:
    """Hậu kiểm kết quả chấm phát âm từ Gemini bằng luật nhất quán Pinyin & đo cao độ F0 vật lý từ WAV.
    Ngăn tình trạng AI khen nhầm `tot` khi học viên đọc sai thanh điệu (vd: đọc `bá` thanh 2 cho mẫu `bà` thanh 4)."""
    muc = str(parsed.get("muc") or "can_cai_thien")
    if muc not in ("tot", "can_cai_thien", "thu_lai"):
        muc = "can_cai_thien"
    nghe_duoc = str(parsed.get("nghe_duoc") or "").strip()[:120]
    pinyin_heard = str(parsed.get("pinyin_nghe_duoc") or "").strip()[:120]
    diem_tot = str(parsed.get("diem_tot") or "").strip()[:240]
    can_cai_thien = str(parsed.get("can_cai_thien") or "").strip()[:260]
    nhan_xet = str(parsed.get("nhan_xet") or "").strip()[:360]

    expected_spoken = analyze_pinyin(target_pinyin)["pinyin_doc"] or (target_pinyin or "")
    expected_norm = normalize_toned_pinyin(expected_spoken)
    heard_norm = normalize_toned_pinyin(pinyin_heard) if pinyin_heard else ""

    # 1) AI tự xác nhận sai thanh điệu nhưng vẫn chọn `tot` -> hạ xuống `can_cai_thien`
    if parsed.get("dung_thanh_dieu") is False and muc == "tot":
        muc = "can_cai_thien"

    # 2) AI nghe ra Pinyin khác thanh điệu/âm so với mẫu -> không được chấm `tot`
    if heard_norm and expected_norm and heard_norm != expected_norm and muc == "tot":
        muc = "can_cai_thien"
        can_cai_thien = f"Âm vừa đọc nghe nghiêng về «{pinyin_heard}», chưa khớp chuẩn với «{expected_spoken}»."
        nhan_xet = (
            f"Gần đúng rồi nè, nhưng thanh điệu vừa đọc nghe giống «{pinyin_heard}» hơn là «{expected_spoken}». "
            f"Bạn nghe lại mẫu chữ {target_han} rồi chỉnh đúng cao độ thử lại nha!"
        )
        if not nghe_duoc or nghe_duoc == target_han:
            nghe_duoc = pinyin_heard

    # 3) Chữ Hán nghe được hoàn toàn không trùng ký tự nào với mẫu -> không được chấm `tot`
    t_han = "".join(_CJK_CHAR_RE.findall(target_han or ""))
    h_han = "".join(_CJK_CHAR_RE.findall(nghe_duoc))
    if t_han and h_han and not any(ch in h_han for ch in t_han) and muc == "tot":
        muc = "thu_lai"
        can_cai_thien = f"Bản ghi nghe thành «{nghe_duoc}», chưa đúng từ mẫu «{target_han}» ({target_pinyin})."
        nhan_xet = f"Âm vừa rồi nghe gần giống «{nghe_duoc}» hơn là {target_han} nè. Nghe lại mẫu rồi đọc thử lần nữa nhé!"

    # 4) Đo cao độ F0 vật lý từ WAV cho từ đơn âm tiết (thanh 1–4): bác bỏ `tot` nếu đường cao độ đi ngược thanh điệu
    tone_check = check_wav_single_syllable_tone(audio, target_pinyin)
    if tone_check and not tone_check["khop"]:
        if muc == "tot":
            muc = "can_cai_thien"
            diem_tot = diem_tot or f"Bạn đã đọc rõ âm đầu của từ «{target_han}»."
            can_cai_thien = tone_check["ly_do"]
            nhan_xet = (
                f"{tone_check['ly_do']} "
                f"Bạn bấm nghe lại mẫu chữ {target_han} rồi đọc lại một nhịp xem có chuẩn hơn không nhé!"
            )
            if tone_check.get("pinyin_nghe_duoc"):
                nghe_duoc = f"{tone_check['pinyin_nghe_duoc']} (Thanh {tone_check['thanh_nghe_duoc']})"
        elif not can_cai_thien:
            can_cai_thien = tone_check["ly_do"]

    return {
        "muc": muc,
        "nghe_duoc": nghe_duoc,
        "diem_tot": diem_tot,
        "can_cai_thien": can_cai_thien,
        "nhan_xet": nhan_xet,
        "nguon": "gemini_audio",
    }


def _tone_coaching(syl: str, tone: int) -> str:
    """Mô tả cụ thể cách chỉnh cao độ/độ dài của đúng thanh điệu cần sửa."""
    if tone == 1:
        return f"thanh thứ 1 của «{syl}» cần giữ giọng cao và kéo ngang đều, không hạ xuống"
    if tone == 2:
        return f"thanh thứ 2 của «{syl}» cần kéo giọng đi lên cao rõ như giọng hỏi ngạc nhiên"
    if tone == 3:
        return f"thanh thứ 3 của «{syl}» cần hạ giọng xuống thật thấp rồi hơi luyến nhẹ lên"
    if tone == 4:
        return f"thanh thứ 4 của «{syl}» cần hạ giọng dứt khoát từ cao xuống thấp, giữ đủ lực, không đọc ngang hay lên giọng"
    return f"âm «{syl}» là thanh nhẹ, đọc ngắn và thả nhẹ hơn âm đứng trước"


def _spoken_syllables(pinyin: str) -> list[tuple[str, int]]:
    """Tách chuỗi Pinyin đã áp dụng biến điệu thành danh sách `[(âm_tiết, số_thanh 0..4)]`."""
    spoken = analyze_pinyin(pinyin)["pinyin_doc"] or (pinyin or "")
    out: list[tuple[str, int]] = []
    for tok in re.findall(r"[A-Za-zāáǎàēéěèīíǐìōóǒòūúǔùǖǘǚǜüÜ']+", spoken):
        for s in _split_word_into_syllables(tok):
            _, tone = _strip_tone(s)
            out.append((s, tone))
    return out


def _pick_focus_syllable(syllables: list[tuple[str, int]]) -> tuple[str, int] | None:
    """Ưu tiên chọn âm tiết mang thanh dễ đọc lệch nhất (thanh 4 -> thanh 3 -> thanh 2 -> thanh 1)."""
    if not syllables:
        return None
    for wanted in (4, 3, 2, 1):
        for syl, tone in syllables:
            if tone == wanted:
                return syl, tone
    return syllables[0]


def evaluate_speaking_attempt(
    chu_han: str,
    pinyin: str,
    am_boi: str,
    nghe_duoc: str | None,
    do_tin_cay: float | None = None,
    thoi_luong_ms: int | None = None,
) -> dict:
    """Phân tích phát âm & thanh điệu chi tiết, trung thực (không khen khi thanh điệu chưa thật sự chuẩn)."""
    target_han = "".join(_CJK_CHAR_RE.findall(chu_han or ""))
    heard_raw = (nghe_duoc or "").strip()
    heard_han = "".join(_CJK_CHAR_RE.findall(heard_raw))
    py_info = analyze_pinyin(pinyin)
    sandhi_tip = py_info["bien_dieu"][0] if py_info["bien_dieu"] else ""
    syllables = _spoken_syllables(pinyin)
    focus = _pick_focus_syllable(syllables)
    focus_tip = _tone_coaching(focus[0], focus[1]) if focus else f"đọc đúng cao độ theo Pinyin chuẩn «{pinyin}»"

    # 1) Chưa thu được tiếng rõ ràng -> không khen, hướng dẫn đọc lại theo mẫu chuẩn
    if not heard_raw:
        return {
            "muc": "can_cai_thien",
            "diem_tot": "Bạn đã chủ động luyện nói và ghi âm lại giọng mình.",
            "can_cai_thien": f"Hệ thống chưa nghe rõ tiếng. Chú ý {focus_tip}.",
            "nhan_xet": (
                "Mình chưa nghe rõ giọng của bạn nè. Ghé gần micro chút xíu rồi nghe mẫu và đọc lại nha, không vội đâu!"
            ),
            "goi_y": sandhi_tip or f"Pinyin chuẩn: {pinyin}",
            "nghe_duoc": "",
        }

    if not target_han:
        return {
            "muc": "can_cai_thien",
            "diem_tot": "Bạn đã đọc to, rõ ràng.",
            "can_cai_thien": f"Đối chiếu lại bản ghi âm với giọng mẫu chuẩn ({pinyin}).",
            "nhan_xet": "Mình đã ghi nhận giọng đọc của bạn. Hãy nghe lại và so sánh kỹ từng thanh điệu với giọng mẫu nhé.",
            "goi_y": sandhi_tip,
            "nghe_duoc": heard_raw,
        }

    # 2) Kiểm tra tốc độ đọc quá nhanh khiến thanh điệu bị nuốt
    syl_count = max(1, len(syllables) or len(target_han))
    min_clear_ms = max(260, syl_count * 165)
    if thoi_luong_ms is not None and 0 < thoi_luong_ms < min_clear_ms:
        return {
            "muc": "can_cai_thien",
            "diem_tot": "Bạn phản xạ nói khá nhanh.",
            "can_cai_thien": f"Đọc hơi nhanh nên thanh điệu chưa tách rõ — đặc biệt chú ý {focus_tip}.",
            "nhan_xet": (
                "Đọc chậm và rõ ràng hơn một chút sẽ tốt hơn nhé! "
                "Mỗi thanh điệu cần giữ đủ độ dài và độ cao. Nghe mẫu rồi thử lại nào!"
            ),
            "goi_y": sandhi_tip or f"Pinyin chuẩn: {pinyin}",
            "nghe_duoc": heard_raw,
        }

    matched = sum(1 for ch in target_han if ch in heard_han)
    ratio = matched / len(target_han)
    conf = float(do_tin_cay) if do_tin_cay is not None else None

    # 3) Khớp trọn chữ Hán: CHỈ khen "đủ chuẩn" khi độ tin cậy nhận diện cao (>= 0.88)
    if heard_han == target_han:
        if conf is not None and conf >= 0.88:
            return {
                "muc": "tot",
                "diem_tot": f"Phát âm rõ từng âm tiết và giữ chuẩn thanh điệu cho «{chu_han}» ({pinyin}).",
                "can_cai_thien": "",
                "nhan_xet": "Phát âm rõ, thanh điệu rất chuẩn! Tuyệt vời!",
                "goi_y": sandhi_tip or f"Pinyin chuẩn: {pinyin}",
                "nghe_duoc": heard_raw,
            }
        # Nghe ra từ nhưng độ tin cậy chưa cao -> thanh điệu chưa thật sắc nét, KHÔNG khen "đúng rồi"
        return {
            "muc": "can_cai_thien",
            "diem_tot": f"Phát âm nghe ra được từ «{chu_han}», âm đầu khá rõ.",
            "can_cai_thien": f"Thanh điệu chưa thật sắc nét: {focus_tip}.",
            "nhan_xet": (
                f"Nghe ra đúng từ rồi nè, nhưng phần thanh điệu chưa thật nét lắm — thử chỉnh nhẹ {focus_tip} nhé. "
                "Nghe lại mẫu một chút rồi đọc lại xem sao nha!"
            ),
            "goi_y": sandhi_tip or f"Pinyin chuẩn: {pinyin}",
            "nghe_duoc": heard_raw,
        }

    # 4) Khớp một phần hoặc lệch chữ / sai thanh -> chỉ ra đúng vị trí âm tiết bị lệch
    bad_idx = next(
        (i for i, ch in enumerate(target_han) if i >= len(heard_han) or heard_han[i] != ch),
        0,
    )
    bad_char = target_han[bad_idx]
    if bad_idx < len(syllables):
        bad_syl, bad_tone = syllables[bad_idx]
    elif focus:
        bad_syl, bad_tone = focus
    else:
        bad_syl, bad_tone = pinyin, 0
    bad_tip = _tone_coaching(bad_syl, bad_tone)

    if ratio >= 0.45:
        good_chars = "".join(ch for ch in target_han if ch in heard_han)
        return {
            "muc": "can_cai_thien",
            "diem_tot": f"Bạn đã đọc rõ được phần «{good_chars}».",
            "can_cai_thien": f"Chữ «{bad_char}» ({bad_syl}) chưa chuẩn thanh: {bad_tip}.",
            "nhan_xet": (
                f"Gần đúng rồi! Bạn đọc rõ phần «{good_chars}», nhưng với chữ «{bad_char}» thì {bad_tip}. "
                "Nghe mẫu rồi thử lại nhé!"
            ),
            "goi_y": sandhi_tip or f"Pinyin chuẩn: {pinyin}",
            "nghe_duoc": heard_raw,
        }

    return {
        "muc": "thu_lai",
        "diem_tot": "Bạn đã mạnh dạn đọc to theo bài.",
        "can_cai_thien": f"Thanh điệu hoặc âm tiết chưa khớp mẫu ({bad_tip}).",
        "nhan_xet": (
            f"Chưa sao đâu nha! Với âm «{bad_syl}», mình chú ý thêm {bad_tip}. "
            "Nghe lại giọng mẫu chậm rãi rồi đọc lại xem, bạn làm được mà!"
        ),
        "goi_y": sandhi_tip or f"Pinyin chuẩn: {pinyin}",
        "nghe_duoc": heard_raw,
    }


_TONE_LABELS: dict[int, str] = {
    1: "Thanh 1 · ngang cao",
    2: "Thanh 2 · kéo lên",
    3: "Thanh 3 · xuống rồi lên",
    4: "Thanh 4 · xuống dứt khoát",
    0: "Thanh nhẹ · ngắn, nhẹ",
}

_INITIAL_ARTICULATION: dict[str, tuple[str, str]] = {
    "b": ("moi", "Khép 2 môi rồi mở nhẹ, KHÔNG bật hơi mạnh."),
    "p": ("moi", "Khép 2 môi rồi bật mạnh luồng hơi ra ngoài."),
    "m": ("moi", "Khép 2 môi, ngân nhẹ âm qua mũi."),
    "f": ("moi", "Răng trên chạm nhẹ môi dưới, thổi hơi ra."),
    "d": ("rang", "Đầu lưỡi chạm sau răng cửa trên, thả nhẹ không bật hơi."),
    "t": ("rang", "Đầu lưỡi chạm sau răng cửa trên, bật luồng hơi rõ."),
    "n": ("rang", "Đầu lưỡi chạm chân răng trên, đẩy nhẹ hơi qua mũi."),
    "l": ("rang", "Đầu lưỡi chạm chân răng trên, thả hơi hai bên lưỡi."),
    "z": ("rang", "Đặt thẳng đầu lưỡi sát sau răng cửa dưới, không bật hơi."),
    "c": ("rang", "Đặt thẳng đầu lưỡi sát sau răng cửa dưới, bật hơi mạnh."),
    "s": ("rang", "Đặt thẳng đầu lưỡi sát sau răng dưới, xì hơi nhẹ qua khe răng."),
    "zh": ("luoi_cong", "Uốn cong đầu lưỡi chạm vòm miệng trên, không bật hơi."),
    "ch": ("luoi_cong", "Uốn cong đầu lưỡi lên vòm miệng trên, bật hơi mạnh."),
    "sh": ("luoi_cong", "Uốn cong đầu lưỡi gần vòm trên, đẩy luồng hơi đều."),
    "r": ("luoi_cong", "Uốn cong đầu lưỡi nhẹ lên vòm trên, rung dây thanh."),
    "j": ("mat_luoi", "Mặt lưỡi nâng sát vòm cứng, khóe miệng hơi dẹt, không bật hơi."),
    "q": ("mat_luoi", "Mặt lưỡi nâng sát vòm cứng, khóe miệng hơi dẹt, bật hơi mạnh."),
    "x": ("mat_luoi", "Mặt lưỡi nâng gần vòm cứng, đẩy hơi nhẹ qua kẽ răng."),
    "g": ("cuong_hong", "Cuống lưỡi nâng chạm vòm mềm, thả nhẹ không bật hơi."),
    "k": ("cuong_hong", "Cuống lưỡi nâng chạm vòm mềm, bật mạnh luồng hơi."),
    "h": ("cuong_hong", "Đẩy hơi nhẹ từ cổ họng, miệng mở tự nhiên."),
    "w": ("tron_moi", "Tròn chúm môi về phía trước rồi mở dần theo vần sau."),
    "y": ("mat_luoi", "Kéo nhẹ khóe miệng sang hai bên, nâng mặt lưỡi."),
}


def build_pronunciation_guide(pinyin: str | None) -> list[dict]:
    """Tạo hướng dẫn trực quan từng âm tiết (đã áp dụng biến điệu):
    - `am_tiet`: âm tiết thực tế khi đọc (vd `ní`, `hǎo`)
    - `thanh`: số thanh 0..4 để vẽ đồ thị cao độ
    - `ten_thanh`: nhãn ngắn của thanh điệu
    - `nhom_khau_hinh`: nhóm khẩu hình (`moi`, `tron_moi`, `rang`, `luoi_cong`, `mat_luoi`, `cuong_hong`)
    - `khau_hinh`: hướng dẫn ngắn đặt môi–răng–lưỡi tiếng Việt"""
    syllables = _spoken_syllables(pinyin or "")
    out: list[dict] = []
    for syl, tone in syllables:
        base, _ = _strip_tone(syl)
        ini = ""
        for cand in _INITIALS:
            if base.startswith(cand):
                ini = cand
                break
        fin = base[len(ini):]
        is_umlaut = "ü" in fin or (ini in ("j", "q", "x", "y") and fin.startswith("u"))

        if ini in _INITIAL_ARTICULATION:
            group, cue = _INITIAL_ARTICULATION[ini]
        elif is_umlaut or fin.startswith(("u", "o")):
            group, cue = "tron_moi", "Tròn môi về phía trước, giữ khẩu hình ổn định."
        elif fin.startswith("a"):
            group, cue = "moi", "Mở rộng miệng tự nhiên, hạ hàm dưới."
        else:
            group, cue = "mat_luoi", "Mở miệng vừa phải, kéo nhẹ khóe môi."

        if is_umlaut:
            group = "tron_moi"
            if "chúm môi" not in cue and "Tròn môi" not in cue:
                cue = f"{cue} Chúm tròn môi như huýt sáo cho âm ü."

        out.append({
            "am_tiet": syl,
            "thanh": tone,
            "ten_thanh": _TONE_LABELS.get(tone, _TONE_LABELS[0]),
            "nhom_khau_hinh": group,
            "khau_hinh": cue,
        })
    return out


def mouth_video_slug(pinyin_so: str | None) -> str:
    """Chuyển Pinyin dạng số (`ni3 hao3`, `ba4`) thành tên tệp an toàn (`ni3_hao3`, `ba4`)."""
    raw = (pinyin_so or "").strip().lower()
    slug = re.sub(r"[^a-z0-9]+", "_", raw).strip("_")
    return slug


def resolve_mouth_video(
    uploads_dir: Path,
    chu_han: str,
    pinyin_so: str | None,
    word_id: int | None = None,
    explicit_url: str | None = None,
) -> str | None:
    """Tìm đường dẫn `/media/khau_hinh/...` nếu tệp video khẩu hình tồn tại trên đĩa (không cần sửa CSDL).

    Thứ tự ưu tiên:
    1) Đường dẫn chỉ định sẵn (`explicit_url`, nếu có trong DB hoặc cấu hình).
    2) `tu_{word_id}.mp4` / `.webm` (cho từ vựng HSK 1 trong bảng `tu_vung`).
    3) `{pinyin_so_slug}.mp4` / `.webm` (vd: `ba4.mp4`, `ma1.mp4`, `ni3_hao3.mp4`).
    4) `{chu_han}.mp4` / `.webm` (vd: `爸.mp4`, `你好.mp4`).
    """
    if explicit_url:
        return explicit_url
    folder = uploads_dir / "khau_hinh"
    if not folder.is_dir():
        return None
    slug = mouth_video_slug(pinyin_so)
    han = (chu_han or "").strip()
    stems: list[str] = []
    if word_id:
        stems.append(f"tu_{int(word_id)}")
    if slug:
        stems.append(slug)
    if han:
        stems.append(han)
    for stem in stems:
        for ext in (".mp4", ".webm"):
            cand = folder / f"{stem}{ext}"
            if cand.is_file() and cand.stat().st_size > 200:
                return f"/media/khau_hinh/{cand.name}"
    return None
