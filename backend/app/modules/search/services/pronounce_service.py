"""Tổng hợp phát âm tiếng Trung (MP3, có bộ nhớ đệm trên đĩa) cho từ điển Tra từ."""
import asyncio
from collections import deque
import hashlib
from pathlib import Path
import re
import threading
import time

import edge_tts
from fastapi import HTTPException

from app.integrations.ai.config import current_ai_config
from app.integrations.ai.media import synthesize_conversational_tts_wav
from app.modules.practice.services.pinyin_guide import (
    build_conversational_tts_text,
    plan_expressive_speech_chunks,
    split_bilingual_speech_segments,
)
from app.storage.static_media import UPLOADS_DIR

TTS_DICT_DIR = UPLOADS_DIR / "tts_dict"
MAX_TTS_CACHE_FILES = 600
MAX_TEXT_LEN = 200
MAX_VI_TEXT_LEN = 450
DEFAULT_EDGE_VI = "vi-VN-HoaiMyNeural"
DEFAULT_EDGE_ZH_CHAT = "zh-CN-XiaoyiNeural"
_CJK_RE = re.compile(r"[\u3400-\u9fff]")
_CTRL_RE = re.compile(r"[\x00-\x1f\x7f]")
_inflight: dict[str, asyncio.Lock] = {}
_rate_lock = threading.Lock()
_rate_buckets: dict[str, deque[float]] = {}


def check_rate_limit(bucket: str, key: str, limit: int, window_sec: int = 60) -> None:
    """Giới hạn tần suất gọn nhẹ theo cửa sổ trượt trong bộ nhớ (chống spam đốt quota AI/TTS)."""
    now = time.monotonic()
    cutoff = now - window_sec
    full_key = f"{bucket}:{key or 'anon'}"
    with _rate_lock:
        if len(_rate_buckets) > 4000:
            stale = [k for k, q in _rate_buckets.items() if not q or q[-1] < cutoff]
            for k in stale:
                _rate_buckets.pop(k, None)
        q = _rate_buckets.setdefault(full_key, deque())
        while q and q[0] <= cutoff:
            q.popleft()
        if len(q) >= limit:
            retry = max(1, int(window_sec - (now - q[0])))
            raise HTTPException(
                status_code=429,
                detail="Bạn gửi yêu cầu quá nhanh, vui lòng đợi vài giây rồi thử lại.",
                headers={"Retry-After": str(retry)},
            )
        q.append(now)


def _prune_tts_cache(max_files: int = MAX_TTS_CACHE_FILES) -> None:
    """Giữ số tệp cache âm thanh trong giới hạn, tự dọn bớt tệp cũ nhất khi vượt trần."""
    try:
        files = [p for p in TTS_DICT_DIR.iterdir() if p.is_file() and p.suffix.lower() in (".mp3", ".wav")]
        if len(files) <= max_files:
            return
        files.sort(key=lambda p: p.stat().st_mtime)
        drop = max(1, len(files) - int(max_files * 0.85))
        for old in files[:drop]:
            try:
                old.unlink(missing_ok=True)
            except OSError:
                pass
    except OSError:
        pass


def clean_pronounce_text(raw: str) -> str:
    txt = _CTRL_RE.sub("", (raw or "").strip())
    if not txt or len(txt) > MAX_TEXT_LEN or not _CJK_RE.search(txt):
        raise HTTPException(status_code=400, detail="Văn bản phát âm phải là tiếng Trung hợp lệ (tối đa 200 ký tự).")
    return txt


def clean_vi_speech_text(raw: str) -> str:
    txt = re.sub(r"\s+", " ", _CTRL_RE.sub(" ", (raw or "").strip()))
    if not txt or len(txt) > MAX_VI_TEXT_LEN:
        raise HTTPException(status_code=400, detail="Văn bản giọng nói AI không hợp lệ (tối đa 450 ký tự).")
    return txt


async def _stream_edge_mp3(txt: str, voice: str, rate: str, pitch: str = "+0Hz") -> bytes:
    last_err: Exception | None = None
    for attempt in range(3):
        try:
            comm = edge_tts.Communicate(txt, voice, rate=rate, pitch=pitch)
            buf = bytearray()
            async for chunk in comm.stream():
                if chunk.get("type") == "audio" and chunk.get("data"):
                    buf.extend(chunk["data"])
            if len(buf) <= 200:
                raise RuntimeError("Dữ liệu âm thanh rỗng")
            return bytes(buf)
        except Exception as exc:
            last_err = exc
            if attempt < 2:
                await asyncio.sleep(0.15 * (attempt + 1))
    raise HTTPException(status_code=503, detail=f"Tạm thời chưa tạo được âm thanh phát âm: {last_err}")


async def _synthesize_cached(txt: str, voice: str, rate: str, pitch: str = "+0Hz") -> Path:
    digest = hashlib.sha1(f"{voice}|{rate}|{pitch}|{txt}".encode("utf-8")).hexdigest()
    TTS_DICT_DIR.mkdir(parents=True, exist_ok=True)
    dest = TTS_DICT_DIR / f"{digest}.mp3"
    if dest.is_file() and dest.stat().st_size > 200:
        return dest

    lock = _inflight.setdefault(digest, asyncio.Lock())
    try:
        async with lock:
            if dest.is_file() and dest.stat().st_size > 200:
                return dest
            data = await _stream_edge_mp3(txt, voice, rate, pitch)
            return _write_cached_atomic(dest, data)
    finally:
        _inflight.pop(digest, None)


def _write_cached_atomic(dest: Path, data: bytes) -> Path:
    tmp = dest.with_name(f"{dest.stem}.{id(data)}.tmp")
    tmp.write_bytes(data)
    tmp.replace(dest)
    _prune_tts_cache()
    return dest


async def get_or_create_mp3(raw_text: str) -> Path:
    txt = clean_pronounce_text(raw_text)
    voice = str(current_ai_config().get("edge_voice_nu") or "zh-CN-XiaoxiaoNeural")
    return await _synthesize_cached(txt, voice, "-10%")


async def get_or_create_vi_mp3(raw_text: str) -> Path:
    """Tổng hợp giọng nói hội thoại tự nhiên, vừa nhịp người học cho Trợ lý Xiang:
    - Ưu tiên Gemini Native TTS nếu khả dụng.
    - Hoặc dùng Edge Neural song song theo từng nhịp câu (`plan_expressive_speech_chunks`, vi `+4%..+10%`, zh `-6%` / `+0Hz`)."""
    cfg = current_ai_config()
    segments = split_bilingual_speech_segments(clean_vi_speech_text(raw_text))
    if not segments:
        raise HTTPException(status_code=400, detail="Không có nội dung văn bản hợp lệ để phát âm.")

    TTS_DICT_DIR.mkdir(parents=True, exist_ok=True)
    key = "|".join(f"{lang}:{seg}" for lang, seg in segments)
    voice_vi = str(cfg.get("edge_voice_vi") or DEFAULT_EDGE_VI)
    voice_zh_chat = str(cfg.get("edge_voice_chat_zh") or DEFAULT_EDGE_ZH_CHAT)

    # Tắt Gemini TTS cho giọng Xiang: giọng Aoede đọc tiếng Việt ra giọng tiếng Anh và chờ mạng lâu; dùng Edge vi-VN
    use_gemini = False
    wav_digest = hashlib.sha1(f"v6|gemini|Aoede|{key}".encode("utf-8")).hexdigest()
    wav_dest = TTS_DICT_DIR / f"{wav_digest}.wav"
    edge_digest = hashlib.sha1(f"v6|edge|{voice_vi}|{voice_zh_chat}|balanced|{key}".encode("utf-8")).hexdigest()
    edge_dest = TTS_DICT_DIR / f"{edge_digest}.mp3"

    if use_gemini and wav_dest.is_file() and wav_dest.stat().st_size > 400:
        return wav_dest

    lock = _inflight.setdefault(key, asyncio.Lock())
    try:
        async with lock:
            if use_gemini:
                if wav_dest.is_file() and wav_dest.stat().st_size > 400:
                    return wav_dest
                wav_bytes = await asyncio.to_thread(
                    synthesize_conversational_tts_wav,
                    build_conversational_tts_text(segments),
                )
                if wav_bytes:
                    return _write_cached_atomic(wav_dest, wav_bytes)

            if edge_dest.is_file() and edge_dest.stat().st_size > 200:
                return edge_dest
            # Tạo các nhịp cảm xúc tiếng Việt và tiếng Trung song song: tốc độ nhanh nhẹn, nhấn nhá lên xuống
            prosody_chunks = plan_expressive_speech_chunks(segments)
            chunks = await asyncio.gather(*(
                _stream_edge_mp3(txt, voice_zh_chat if lang == "zh" else voice_vi, rate, pitch)
                for lang, txt, rate, pitch in prosody_chunks
            ))
            return _write_cached_atomic(edge_dest, b"".join(chunks))
    finally:
        _inflight.pop(key, None)
