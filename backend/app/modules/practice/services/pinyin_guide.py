"""Tiện ích phân tích Pinyin và kiểm tra thanh điệu từ âm thanh."""
import array
import io
import math
import re
import statistics
import unicodedata
import wave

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


def normalize_toned_pinyin(value: str | None) -> str:
    """Chuẩn hóa Pinyin GIỮ NGUYÊN thanh điệu (chấp nhận cả `ni3` lẫn `nǐ`, bỏ khoảng trắng & dấu câu)."""
    marked = unicodedata.normalize("NFC", numbered_to_marked_pinyin(value).lower())
    return re.sub(r"[^a-zāáǎàēéěèīíǐìōóǒòūúǔùǖǘǚǜü]+", "", marked)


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
            f"Âm vừa đọc gần đạt rồi, tuy nhiên thanh điệu nghe giống «{pinyin_heard}» hơn là «{expected_spoken}». "
            f"Bạn nghe lại mẫu chữ {target_han} rồi chỉnh lại cao độ và đọc thử lần nữa nhé!"
        )
        if not nghe_duoc or nghe_duoc == target_han:
            nghe_duoc = pinyin_heard

    # 3) Chữ Hán nghe được hoàn toàn không trùng ký tự nào với mẫu -> không được chấm `tot`
    t_han = "".join(_CJK_CHAR_RE.findall(target_han or ""))
    h_han = "".join(_CJK_CHAR_RE.findall(nghe_duoc))
    if t_han and h_han and not any(ch in h_han for ch in t_han) and muc == "tot":
        muc = "thu_lai"
        can_cai_thien = f"Bản ghi nghe thành «{nghe_duoc}», chưa đúng từ mẫu «{target_han}» ({target_pinyin})."
        nhan_xet = f"Âm vừa rồi nghe gần giống «{nghe_duoc}» hơn là {target_han}. Bạn nghe lại giọng mẫu rồi đọc thử lần nữa nhé!"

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


def _spoken_syllables(pinyin: str) -> list[tuple[str, int]]:
    """Tách chuỗi Pinyin đã áp dụng biến điệu thành danh sách `[(âm_tiết, số_thanh 0..4)]`."""
    spoken = analyze_pinyin(pinyin)["pinyin_doc"] or (pinyin or "")
    out: list[tuple[str, int]] = []
    for tok in re.findall(r"[A-Za-zāáǎàēéěèīíǐìōóǒòūúǔùǖǘǚǜüÜ']+", spoken):
        for s in _split_word_into_syllables(tok):
            _, tone = _strip_tone(s)
            out.append((s, tone))
    return out
