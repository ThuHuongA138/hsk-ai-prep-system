"""Gọi AI tạo giọng đọc tiếng Trung, tạo hình minh họa, nhìn ảnh và nghe lại (hỗ trợ mặc định miễn phí 100%).

- Giọng đọc tiếng Trung (TTS): Mặc định dùng `edge-tts` + `miniaudio` (miễn phí, không cần API key, trả PCM 24 kHz 16-bit mono).
- Tạo hình minh họa: Mặc định dùng Pollinations Flux miễn phí (không cần API key); tự ưu tiên HuggingFace `FLUX.1-schnell` nếu có `HF_API_KEY`.
- Nhìn ảnh & Nghe lại: Tự tương thích Google Gemini miễn phí, Groq miễn phí và OpenAI.
- Không giữ giao dịch CSDL khi gọi các hàm này. Không ghi khóa API vào log.
"""
import asyncio
import base64
import logging
import random
import re
import threading
import time
import urllib.parse
from concurrent.futures import ThreadPoolExecutor

import requests
from openai import OpenAIError

from app.integrations.ai.client import AiNotConfiguredError, AiProviderError, get_ai_client
from app.integrations.ai.config import (
    MEDIA_TIMEOUT_SECONDS,
    current_ai_config,
    edge_tts_available,
    image_ready,
    is_gemini_endpoint,
    is_real_openai_endpoint,
    resolve_stt_mode,
    resolve_vision_model,
    stt_ready,
    tts_ready,
    vision_ready,
)
from app.modules.practice.services.pinyin_guide import (
    enforce_gemini_tone_consistency,
    pcm16_to_wav_bytes,
)

PCM_RATE = 24000  # Chuẩn PCM 24 kHz, 16-bit signed, mono để ghép băng nghe WAV/MP3
_GEMINI_TTS_MODEL = "gemini-2.5-flash-preview-tts"
_GEMINI_TTS_VOICE = "Aoede"
_GEMINI_TTS_COOLDOWN_UNTIL = 0.0
_IMG_SEMAPHORE = threading.BoundedSemaphore(1)
_POLLINATIONS_COOLDOWN_UNTIL = 0.0
_WIKI_LOCK = threading.Lock()
_RECENT_WIKI_URLS: list[str] = []
_BLANK_RE = re.compile(r"_{2,}|（\s*）|\(\s*\)")
_STOP_WORDS = {
    "a", "an", "the", "of", "in", "on", "at", "with", "and", "or", "to", "for", "from", "by",
    "clear", "realistic", "photograph", "photo", "picture", "used", "chinese", "proficiency",
    "exam", "hsk", "show", "exactly", "this", "scene", "single", "subject", "action", "natural",
    "daylight", "clean", "uncluttered", "background", "strictly", "no", "text", "letters",
    "characters", "numbers", "signs", "logos", "watermarks", "young", "person",
}
_BAD_TITLE_TOKENS = ("map", "diagram", "chart", "graph", "logo", "icon", "flag", "stamp", "document", "page", "scan", "poster", "sign", "coat_of_arms")


def _detect_image_ext(data: bytes) -> str | None:
    if not data or len(data) < 1024:
        return None
    if data.startswith(b"\xff\xd8\xff"):
        return "jpg"
    if data.startswith(b"\x89PNG"):
        return "png"
    if data.startswith(b"RIFF") and data[8:12] == b"WEBP":
        return "webp"
    return None


def _resolve_edge_voice(voice: str, cfg: dict) -> str:
    v = (voice or "").strip()
    if "Neural" in v:
        return v
    low = v.lower()
    if low in ("nam", "onyx", "echo", "fable", "ash", "male"):
        return cfg["edge_voice_nam"]
    if low in ("nu", "nova", "shimmer", "coral", "female"):
        return cfg["edge_voice_nu"]
    return cfg["edge_voice_hoi"]


def _run_coro_sync(coro):
    """Chạy coroutine an toàn dù gọi từ luồng đồng bộ hay luồng đang có sẵn event loop."""
    try:
        asyncio.get_running_loop()
    except RuntimeError:
        return asyncio.run(coro)
    with ThreadPoolExecutor(max_workers=1) as pool:
        return pool.submit(asyncio.run, coro).result()


def _edge_speech_pcm(text: str, voice: str, slow: bool, cfg: dict) -> bytes:
    if not edge_tts_available():
        raise AiNotConfiguredError("Chưa cài đặt gói edge-tts và miniaudio")
    import edge_tts
    import miniaudio

    cleaned = _BLANK_RE.sub("，", (text or "").strip())
    if not cleaned:
        raise AiProviderError("Nội dung cần đọc đang trống")
    edge_voice = _resolve_edge_voice(voice, cfg)
    rate = "-16%" if slow else "-4%"

    async def _synthesize() -> bytes:
        comm = edge_tts.Communicate(cleaned, edge_voice, rate=rate)
        audio_mp3 = bytearray()
        async for chunk in comm.stream():
            if chunk.get("type") == "audio" and chunk.get("data"):
                audio_mp3.extend(chunk["data"])
        return bytes(audio_mp3)

    last_err: Exception | None = None
    for attempt in range(3):
        try:
            mp3_bytes = _run_coro_sync(_synthesize())
            if mp3_bytes:
                decoded = miniaudio.decode(
                    mp3_bytes,
                    output_format=miniaudio.SampleFormat.SIGNED16,
                    nchannels=1,
                    sample_rate=PCM_RATE,
                )
                pcm = decoded.samples.tobytes()
                if pcm:
                    return pcm
            last_err = AiProviderError("Dịch vụ giọng đọc trả về rỗng")
        except Exception as err:
            last_err = err
            if attempt < 2:
                time.sleep(1.0 * (attempt + 1))
    raise AiProviderError("Không tạo được giọng đọc tiếng Trung, vui lòng kiểm tra mạng và thử lại") from last_err


def _openai_speech_pcm(text: str, voice: str, slow: bool, cfg: dict) -> bytes:
    model = cfg["tts_model"] or "gpt-4o-mini-tts"
    oa_voice = voice if voice in ("alloy", "ash", "coral", "echo", "fable", "onyx", "nova", "sage", "shimmer") else (
        "onyx" if voice == "nam" else ("nova" if voice == "nu" else "alloy")
    )
    client = get_ai_client().with_options(timeout=MEDIA_TIMEOUT_SECONDS)
    kwargs = {"model": model, "voice": oa_voice, "input": text, "response_format": "pcm"}
    if model.startswith("gpt-"):
        kwargs["instructions"] = (
            "Speak in clear standard Mandarin Chinese like an official HSK listening recording, "
            + ("at a slow pace." if slow else "at a moderate pace.")
        )
    elif slow:
        kwargs["speed"] = 0.85
    response = client.audio.speech.create(**kwargs)
    data = response.read()
    if not data:
        raise AiProviderError("Dịch vụ giọng đọc trả về rỗng")
    return data


def speech_pcm(text: str, voice: str, slow: bool = False) -> bytes:
    """Đọc một câu tiếng Trung, trả PCM thô 24 kHz 16-bit mono (để ghép nhiều giọng và chèn khoảng lặng)."""
    if not tts_ready():
        raise AiNotConfiguredError("Chưa sẵn sàng bộ tạo giọng đọc AI")
    cfg = current_ai_config()
    want_openai = (
        cfg["tts_provider"] == "openai"
        or (
            cfg["tts_provider"] not in ("edge", "free")
            and bool(cfg["api_key"] and cfg["tts_model"])
            and cfg["tts_model"] not in ("edge-tts", "free")
            and is_real_openai_endpoint(cfg["base_url"])
        )
    )
    if want_openai:
        try:
            return _openai_speech_pcm(text, voice, slow, cfg)
        except Exception:
            if not edge_tts_available():
                raise AiProviderError("Không tạo được giọng đọc từ OpenAI")
    return _edge_speech_pcm(text, voice, slow, cfg)


def _hf_image_bytes(prompt: str, hf_key: str) -> tuple[bytes, str]:
    resp = requests.post(
        "https://router.huggingface.co/hf-inference/models/black-forest-labs/FLUX.1-schnell",
        headers={"Authorization": f"Bearer {hf_key}", "Accept": "image/jpeg"},
        json={"inputs": prompt[:900]},
        timeout=45,
    )
    if resp.status_code != 200:
        raise AiProviderError(f"HuggingFace trả mã {resp.status_code}")
    ext = _detect_image_ext(resp.content)
    if not ext:
        raise AiProviderError("Dữ liệu ảnh HuggingFace không hợp lệ")
    return resp.content, ext


def _extract_search_queries(prompt: str, keywords: str = "") -> list[str]:
    queries: list[str] = []
    if keywords:
        kw = " ".join(re.findall(r"[A-Za-z]{2,}", keywords.lower()))
        if kw:
            words = kw.split()
            queries.append(" ".join(words[:5]))
            if len(words) > 3:
                queries.append(" ".join(words[:3]))
            if len(words) > 2:
                queries.append(" ".join(words[:2]))
    tokens = [w for w in re.findall(r"[A-Za-z]{3,}", (prompt or "").lower()) if w not in _STOP_WORDS]
    if tokens:
        queries.append(" ".join(tokens[:4]))
        if len(tokens) > 2:
            queries.append(" ".join(tokens[:2]))
    return list(dict.fromkeys(q for q in queries if q))


def _wikimedia_image_bytes(prompt: str, keywords: str = "") -> tuple[bytes, str]:
    """Tải ảnh chụp đời thực miễn phí từ kho Wikimedia Commons (không giới hạn lượt, tốc độ < 0.5 giây/ảnh)."""
    headers = {"User-Agent": "XianglingoHSK/1.0 (educational HSK exam builder; mailto:admin@xianglingo.local)"}
    queries = _extract_search_queries(prompt, keywords) or ["everyday life object"]
    for q in queries:
        try:
            resp = requests.get(
                "https://commons.wikimedia.org/w/api.php",
                params={
                    "action": "query",
                    "generator": "search",
                    "gsrnamespace": 6,
                    "gsrsearch": f"filetype:bitmap {q}",
                    "gsrlimit": 12,
                    "prop": "imageinfo",
                    "iiprop": "url|mime",
                    "iiurlwidth": 640,
                    "format": "json",
                },
                headers=headers,
                timeout=15,
            )
            if resp.status_code != 200:
                continue
            pages = list(((resp.json().get("query") or {}).get("pages") or {}).values())
            random.shuffle(pages)
            for page in pages:
                title = (page.get("title") or "").lower().replace(" ", "_")
                if any(bad in title for bad in _BAD_TITLE_TOKENS):
                    continue
                info = (page.get("imageinfo") or [{}])[0]
                mime = info.get("mime") or ""
                url = info.get("thumburl") or info.get("url")
                if not url or mime not in ("image/jpeg", "image/png", "image/webp"):
                    continue
                with _WIKI_LOCK:
                    if url in _RECENT_WIKI_URLS:
                        continue
                img_resp = requests.get(url, headers=headers, timeout=18)
                if img_resp.status_code == 200:
                    ext = _detect_image_ext(img_resp.content)
                    if ext:
                        with _WIKI_LOCK:
                            _RECENT_WIKI_URLS.append(url)
                            if len(_RECENT_WIKI_URLS) > 120:
                                del _RECENT_WIKI_URLS[:40]
                        return img_resp.content, ext
        except Exception:
            continue
    raise AiProviderError("Không tìm được ảnh minh họa phù hợp")


def _pollinations_image_bytes(prompt: str) -> tuple[bytes, str]:
    global _POLLINATIONS_COOLDOWN_UNTIL
    if time.monotonic() < _POLLINATIONS_COOLDOWN_UNTIL:
        raise AiProviderError("Pollinations đang tạm giới hạn tốc độ IP")
    short_prompt = " ".join((prompt or "").split())[:550]
    encoded = urllib.parse.quote(short_prompt, safe="")
    seed = random.randint(1000, 999999)
    url = f"https://image.pollinations.ai/prompt/{encoded}?width=640&height=480&nologo=true&seed={seed}&model=flux"
    with _IMG_SEMAPHORE:
        if time.monotonic() < _POLLINATIONS_COOLDOWN_UNTIL:
            raise AiProviderError("Pollinations đang tạm giới hạn tốc độ IP")
        try:
            resp = requests.get(
                url,
                headers={"User-Agent": "Mozilla/5.0 Xianglingo-HSK/1.0"},
                timeout=18,
            )
            if resp.status_code == 200:
                ext = _detect_image_ext(resp.content)
                if ext:
                    time.sleep(1.2)
                    return resp.content, ext
            if resp.status_code in (429, 500, 502, 503, 504):
                _POLLINATIONS_COOLDOWN_UNTIL = time.monotonic() + 35.0
            raise AiProviderError(f"Cổng tạo hình trả mã {resp.status_code}")
        except AiProviderError:
            raise
        except Exception as err:
            _POLLINATIONS_COOLDOWN_UNTIL = time.monotonic() + 20.0
            raise AiProviderError("Cổng vẽ AI phản hồi chậm") from err


def _openai_image_bytes(prompt: str, cfg: dict) -> tuple[bytes, str]:
    model = cfg["image_model"] or "gpt-image-1"
    client = get_ai_client().with_options(timeout=MEDIA_TIMEOUT_SECONDS)
    kwargs = {"model": model, "prompt": prompt, "n": 1, "size": "1024x1024"}
    if model.startswith("gpt-image"):
        kwargs.update({"quality": cfg["image_quality"], "output_format": "jpeg"})
        ext = "jpg"
    else:
        kwargs["response_format"] = "b64_json"
        ext = "png"
    response = client.images.generate(**kwargs)
    b64 = response.data[0].b64_json if response.data else None
    if not b64:
        raise AiProviderError("Dịch vụ tạo hình trả về rỗng")
    return base64.b64decode(b64), ext


def image_bytes(prompt: str, keywords: str = "") -> tuple[bytes, str]:
    """Tạo một hình minh họa đề HSK; đảm bảo luôn có hình thật sắc nét (OpenAI -> HuggingFace -> Pollinations -> Wikimedia Commons)."""
    if not image_ready():
        raise AiNotConfiguredError("Chưa sẵn sàng bộ tạo hình AI")
    cfg = current_ai_config()
    want_openai = (
        cfg["image_provider"] == "openai"
        or (
            cfg["image_provider"] not in ("pollinations", "huggingface", "wikimedia", "free")
            and bool(cfg["api_key"] and cfg["image_model"])
            and cfg["image_model"] not in ("pollinations", "flux", "free")
            and is_real_openai_endpoint(cfg["base_url"])
        )
    )
    if want_openai:
        try:
            return _openai_image_bytes(prompt, cfg)
        except Exception:
            pass
    if cfg["hf_api_key"] and cfg["image_provider"] not in ("pollinations", "wikimedia"):
        try:
            return _hf_image_bytes(prompt, cfg["hf_api_key"])
        except Exception:
            pass
    if cfg["image_provider"] != "wikimedia":
        try:
            return _pollinations_image_bytes(prompt)
        except Exception:
            pass
    return _wikimedia_image_bytes(prompt, keywords)


def look_at_image(image: bytes, mime: str, question: str) -> str:
    """Cho model nhìn ảnh và trả lời (tự động dùng Gemini Vision nếu đang cấu hình Gemini)."""
    model = resolve_vision_model()
    if not model:
        raise AiNotConfiguredError("Chưa cấu hình model nhìn ảnh")
    client = get_ai_client().with_options(timeout=MEDIA_TIMEOUT_SECONDS)
    url = f"data:{mime};base64,{base64.b64encode(image).decode()}"
    try:
        response = client.chat.completions.create(
            model=model,
            messages=[{"role": "user", "content": [
                {"type": "text", "text": question},
                {"type": "image_url", "image_url": {"url": url}},
            ]}],
        )
        reply = (response.choices[0].message.content or "").strip() if response.choices else ""
    except OpenAIError as error:
        raise AiProviderError("Không gọi được model nhìn ảnh") from error
    except Exception as error:
        raise AiProviderError("Lỗi kết nối model nhìn ảnh") from error
    if not reply:
        raise AiProviderError("Model nhìn ảnh trả về rỗng")
    return reply


def _gemini_rest_headers(api_key: str) -> dict[str, str]:
    headers = {"Content-Type": "application/json"}
    if api_key.startswith("AIza"):
        headers["x-goog-api-key"] = api_key
    else:
        headers["Authorization"] = f"Bearer {api_key}"
    return headers


def _gemini_native_audio_json(
    cfg: dict,
    model: str,
    prompt: str,
    audio_b64: str,
    mime_type: str,
) -> str | None:
    """Gọi trực tiếp Gemini REST `generateContent` với `inline_data` (hỗ trợ cả AIza key lẫn Bearer token)."""
    api_key = cfg.get("api_key") or ""
    if not api_key or not model:
        return None
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
    payload = {
        "contents": [{
            "parts": [
                {"text": prompt},
                {"inline_data": {"mime_type": mime_type, "data": audio_b64}},
            ],
        }],
        "generationConfig": {"responseMimeType": "application/json", "temperature": 0.2},
    }
    resp = requests.post(url, headers=_gemini_rest_headers(api_key), json=payload, timeout=20)
    if not resp.ok:
        logging.getLogger(__name__).warning("Gemini native audio HTTP %s (%s): %s", resp.status_code, model, resp.text[:240])
        return None
    data = resp.json()
    parts = (((data.get("candidates") or [{}])[0].get("content") or {}).get("parts") or [])
    return "".join(str(p.get("text") or "") for p in parts).strip()


def synthesize_conversational_tts_wav(spoken_text: str, timeout_seconds: float = 1.5) -> bytes | None:
    """Tạo giọng nói hội thoại tự nhiên, biểu cảm (kiểu Dola AI) bằng Gemini Native TTS; trả None nếu không sẵn sàng."""
    global _GEMINI_TTS_COOLDOWN_UNTIL
    if time.monotonic() < _GEMINI_TTS_COOLDOWN_UNTIL:
        return None
    cfg = current_ai_config()
    api_key = cfg.get("api_key") or ""
    if not api_key or not is_gemini_endpoint(cfg.get("base_url")) or cfg.get("tts_provider") == "edge":
        return None
    cleaned = (spoken_text or "").strip()
    if not cleaned:
        return None

    url = f"https://generativelanguage.googleapis.com/v1beta/models/{_GEMINI_TTS_MODEL}:generateContent"
    styled_prompt = (
        "Nói bằng giọng nữ trẻ trung, thân thiện, vui tươi tự nhiên như người bạn đồng hành học tiếng Trung; "
        "giữ nhịp độ nói vừa phải, rõ chữ để người mới học dễ nghe theo; "
        "khi khen 'Tuyệt vời!' thì nhấn giọng hào hứng vừa đủ rồi nối nhịp mượt mà "
        f"(chữ Hán đọc chậm rãi, rõ thanh điệu chuẩn phổ thông): {cleaned}"
    )
    payload = {
        "contents": [{"parts": [{"text": styled_prompt}]}],
        "generationConfig": {
            "responseModalities": ["AUDIO"],
            "speechConfig": {
                "voiceConfig": {"prebuiltVoiceConfig": {"voiceName": _GEMINI_TTS_VOICE}},
            },
        },
    }
    try:
        resp = requests.post(url, headers=_gemini_rest_headers(api_key), json=payload, timeout=timeout_seconds)
        if not resp.ok:
            cooldown = 3600.0 if resp.status_code in (400, 401, 403, 404) else 600.0
            _GEMINI_TTS_COOLDOWN_UNTIL = time.monotonic() + cooldown
            logging.getLogger(__name__).warning("Gemini TTS HTTP %s: %s", resp.status_code, resp.text[:200])
            return None
        data = resp.json()
        parts = (((data.get("candidates") or [{}])[0].get("content") or {}).get("parts") or [])
        for part in parts:
            inline = part.get("inlineData") or part.get("inline_data") or {}
            b64 = inline.get("data") or ""
            if not b64:
                continue
            pcm = base64.b64decode(b64)
            if len(pcm) <= 400:
                continue
            mime = str(inline.get("mimeType") or inline.get("mime_type") or "")
            rate_m = re.search(r"rate=(\d+)", mime)
            rate = int(rate_m.group(1)) if rate_m else PCM_RATE
            return pcm16_to_wav_bytes(pcm, sample_rate=rate)
    except Exception as exc:
        _GEMINI_TTS_COOLDOWN_UNTIL = time.monotonic() + 600.0
        logging.getLogger(__name__).warning("Gemini TTS fallback sang Edge TTS: %s", str(exc)[:180])
    return None


def _extract_json_dict(raw: str) -> dict | None:
    import json
    m = re.search(r"\{.*\}", raw or "", re.DOTALL)
    if not m:
        return None
    try:
        parsed = json.loads(m.group(0))
        return parsed if isinstance(parsed, dict) else None
    except Exception:
        return None


def evaluate_pronunciation_audio(
    audio: bytes,
    filename: str,
    target_han: str,
    target_pinyin: str,
) -> dict | None:
    """Nghe trực tiếp file ghi âm thật của học viên để đánh giá phát âm & thanh điệu tiếng Trung.
    - Ưu tiên audio WAV/MP3 qua OpenAI-compatible `input_audio` của Gemini, kèm dự phòng model `gemini-2.5-flash`
      và cổng native `generateContent` nếu endpoint OpenAI-compat từ chối định dạng.
    - Nếu dùng Groq/OpenAI Whisper: chép lời thật từ file ghi âm.
    - Trả `{"loi_ai": "..."}` nếu lỗi kết nối/model để backend không báo nhầm là người dùng không nói."""
    mode, model = resolve_stt_mode()
    if not (mode and model) or not audio:
        return None

    cfg = current_ai_config()
    client = get_ai_client().with_options(timeout=MEDIA_TIMEOUT_SECONDS)
    if mode == "gemini_chat":
        ext = filename.rsplit(".", 1)[-1].lower() if "." in filename else "wav"
        fmt = ext if ext in ("wav", "mp3", "ogg", "m4a", "webm") else "wav"
        openai_fmt = fmt if fmt in ("wav", "mp3") else "wav"
        mime_map = {"wav": "audio/wav", "mp3": "audio/mp3", "ogg": "audio/ogg", "m4a": "audio/mp4", "webm": "audio/webm"}
        mime_type = mime_map.get(fmt, "audio/wav")
        audio_b64 = base64.b64encode(audio).decode()

        prompt = (
            f"Bạn là giáo viên luyện phát âm & thanh điệu tiếng Trung cực kỳ tinh tai và trung thực cho người Việt.\n"
            f"Học viên đang tập nói mẫu: «{target_han}» (Pinyin chuẩn: {target_pinyin}).\n"
            "Hãy NGHE THẬT KỸ cao độ (pitch) thực tế trong đoạn ghi âm đính kèm — TUYỆT ĐỐI KHÔNG tự đoán theo từ mẫu:\n"
            "1. Xác định chính xác Pinyin CÓ DẤU THANH đúng với những gì bạn nghe được vào `pinyin_nghe_duoc` và chữ tương ứng vào `nghe_duoc`.\n"
            "   - Chú ý đặc biệt lỗi sai thanh điệu rất hay gặp: đọc lên giọng như dấu sắc (Thanh 2, vd `bá`) khi mẫu là Thanh 4 rơi mạnh xuống thấp (vd `bà`), hoặc đọc ngang (Thanh 1, vd `bā`) thay vì Thanh 4/Thanh 3.\n"
            "   - Nếu học viên đọc `bá` (lên giọng) cho mẫu `bà` (xuống giọng) thì PHẢI ghi `pinyin_nghe_duoc` là `bá`, `dung_thanh_dieu` là `false` và KHÔNG ĐƯỢC chấm `tot`.\n"
            "   - Nếu chỉ có tiếng ồn/im lặng thì ghi chuỗi rỗng \"\".\n"
            "2. Đặt `dung_thanh_dieu` = `true` CHỈ KHI hướng cao độ khớp rõ ràng với thanh điệu mẫu (Thanh 1 ngang cao đều; Thanh 2 kéo lên rõ; Thanh 3 xuống thấp rồi hơi lên; Thanh 4 rơi dứt khoát từ cao xuống thấp).\n"
            "3. Chọn `muc` trung thực:\n"
            "   - `tot`: CHỈ chọn khi đúng phụ âm + vần VÀ `dung_thanh_dieu` = `true`.\n"
            "   - `can_cai_thien`: nghe đúng âm cơ bản nhưng sai thanh điệu (vd đọc `bá` thay vì `bà`), thanh điệu mờ hoặc đọc hơi nhanh.\n"
            "   - `thu_lai`: đọc sang âm khác hẳn hoặc bản ghi im lặng/nhiễu.\n"
            "4. Viết `nhan_xet` bằng giọng điệu bạn bè gần gũi, nhẹ nhàng khích lệ (2 câu ngắn, dùng 'nhé/nha', không gắt gỏng); chỉ thẳng thanh điệu vừa đọc bị lệch hướng nào và cách chỉnh. Khi nhắc chữ tiếng Trung viết bằng CHỮ HÁN (ví dụ 爸, 对不起), KHÔNG viết âm bồi.\n"
            'Chỉ trả JSON hợp lệ: {"muc": "tot|can_cai_thien|thu_lai", "dung_thanh_dieu": true, "pinyin_nghe_duoc": "...", "nghe_duoc": "...", "diem_tot": "...", "can_cai_thien": "...", "nhan_xet": "..."}'
        )

        # Thử lần lượt model cấu hình và gemini-2.5-flash (hỗ trợ audio tốt nhất)
        candidate_models = list(dict.fromkeys([m for m in (model, "gemini-2.5-flash") if m]))
        last_err = ""
        for cand_model in candidate_models:
            # 1) Thử qua OpenAI-compatible input_audio (yêu cầu wav/mp3)
            if fmt in ("wav", "mp3"):
                try:
                    response = client.chat.completions.create(
                        model=cand_model,
                        messages=[{
                            "role": "user",
                            "content": [
                                {"type": "text", "text": prompt},
                                {"type": "input_audio", "input_audio": {"data": audio_b64, "format": openai_fmt}},
                            ],
                        }],
                    )
                    raw = (response.choices[0].message.content or "").strip() if response.choices else ""
                    parsed = _extract_json_dict(raw)
                    if parsed and parsed.get("muc") in ("tot", "can_cai_thien", "thu_lai"):
                        return enforce_gemini_tone_consistency(parsed, audio, target_han, target_pinyin)
                except Exception as exc:
                    last_err = str(exc)
                    logging.getLogger(__name__).warning("Gemini OpenAI-compat audio lỗi (%s): %s", cand_model, last_err[:200])

            # 2) Thử qua Gemini native generateContent (hỗ trợ mọi format wav/webm/ogg/m4a)
            try:
                raw_native = _gemini_native_audio_json(cfg, cand_model, prompt, audio_b64, mime_type)
                parsed = _extract_json_dict(raw_native or "")
                if parsed and parsed.get("muc") in ("tot", "can_cai_thien", "thu_lai"):
                    return enforce_gemini_tone_consistency(parsed, audio, target_han, target_pinyin)
            except Exception as exc:
                last_err = str(exc)
                logging.getLogger(__name__).warning("Gemini native audio lỗi (%s): %s", cand_model, last_err[:200])

        return {"loi_ai": last_err or "Mô hình AI tạm thời chưa xử lý được tệp ghi âm."}

    # Whisper / OpenAI STT: chép nguyên văn từ tệp âm thanh thật
    try:
        response = client.audio.transcriptions.create(
            model=model,
            file=(filename, audio),
            language="zh",
        )
        heard = (getattr(response, "text", "") or "").strip()
        return {"nghe_duoc": heard, "nguon": "stt"}
    except Exception as exc:
        logging.getLogger(__name__).exception("Whisper/STT nghe ghi âm thất bại")
        return {"loi_ai": str(exc)}


def answer_study_voice_question(audio: bytes, filename: str, context: str) -> dict | None:
    """Nghe câu hỏi bằng giọng nói tiếng Việt của học viên và trả lời trực tiếp theo ngữ cảnh bài học."""
    mode, model = resolve_stt_mode()
    if not (mode and model) or not audio:
        return None
    cfg = current_ai_config()
    client = get_ai_client().with_options(timeout=MEDIA_TIMEOUT_SECONDS)
    ext = filename.rsplit(".", 1)[-1].lower() if "." in filename else "wav"
    fmt = ext if ext in ("wav", "mp3", "ogg", "m4a", "webm") else "wav"
    mime_map = {"wav": "audio/wav", "mp3": "audio/mp3", "ogg": "audio/ogg", "m4a": "audio/mp4", "webm": "audio/webm"}
    audio_b64 = base64.b64encode(audio).decode()

    prompt = (
        "Bạn là Xiang, cô bạn đồng hành học tiếng Trung siêu thân thiện, hơi lầy lội và hài hước duyên dáng cho người Việt.\n"
        "Hãy NGHE câu hỏi trong đoạn ghi âm của học viên và trả lời trực tiếp, thông minh theo đúng ngữ cảnh đang học:\n"
        f"{context}\n\n"
        "Quy tắc:\n"
        "- Chép lại câu hỏi bạn nghe được vào `cau_hoi`.\n"
        "- Trả lời vào `tra_loi` (2–3 câu tiếng Việt ngắn gọn, vui vẻ hài hước tự nhiên như bạn thân cổ vũ; đổi cách nói sáng tạo theo đúng từ đang học, KHÔNG lặp đi lặp lại cùng một câu cửa miệng 'úi giời', tuyệt đối không chê bai hay lên lớp).\n"
        "- Nếu học viên bảo KHÓ NGHE, NGHE KHÔNG HIỂU hoặc hỏi cách đọc: ĐỪNG trả lời chung chung bảo nghe lại! Hãy ví von ngay chữ đang học nghe gần giống chữ/âm nào trong tiếng Việt (dựa vào Gợi ý âm gần tiếng Việt, ví dụ 爸 đọc gần giống như 'ba' hoặc 'pà' nhưng môi bật gọn và hạ giọng mạnh xuống), kèm cách đặt môi/lưỡi ngắn gọn.\n"
        "- Khi nhắc chữ tiếng Trung cần phát âm mẫu hãy viết bằng CHỮ HÁN (hệ thống tự đọc giọng bản xứ); nếu ví von âm tiếng Việt thì viết tự nhiên dạng chữ Việt (như 'ba', 'pà', 'ma').\n"
        'Chỉ trả JSON hợp lệ: {"cau_hoi": "...", "tra_loi": "..."}'
    )

    if mode == "gemini_chat":
        for cand_model in list(dict.fromkeys([m for m in (model, "gemini-2.5-flash") if m])):
            try:
                raw_native = _gemini_native_audio_json(cfg, cand_model, prompt, audio_b64, mime_map.get(fmt, "audio/wav"))
                parsed = _extract_json_dict(raw_native or "")
                if parsed and parsed.get("tra_loi"):
                    return {
                        "cau_hoi": str(parsed.get("cau_hoi") or "").strip()[:300],
                        "tra_loi": str(parsed.get("tra_loi") or "").strip()[:500],
                    }
            except Exception:
                pass
            if fmt in ("wav", "mp3"):
                try:
                    response = client.with_options(timeout=18, max_retries=0).chat.completions.create(
                        model=cand_model,
                        messages=[{
                            "role": "user",
                            "content": [
                                {"type": "text", "text": prompt},
                                {"type": "input_audio", "input_audio": {"data": audio_b64, "format": fmt}},
                            ],
                        }],
                    )
                    raw = (response.choices[0].message.content or "").strip() if response.choices else ""
                    parsed = _extract_json_dict(raw)
                    if parsed and parsed.get("tra_loi"):
                        return {
                            "cau_hoi": str(parsed.get("cau_hoi") or "").strip()[:300],
                            "tra_loi": str(parsed.get("tra_loi") or "").strip()[:500],
                        }
                except Exception:
                    pass
        return None

    try:
        response = client.audio.transcriptions.create(model=model, file=(filename, audio), language="vi")
        heard = (getattr(response, "text", "") or "").strip()
        if not heard:
            return None
        return {"cau_hoi": heard, "tra_loi": ""}
    except Exception:
        return None


def transcribe(audio: bytes, filename: str) -> str:
    """Nghe tệp âm thanh tiếng Trung và chép ra chữ (hỗ trợ Gemini Multimodal Audio, Groq Whisper miễn phí và OpenAI)."""
    mode, model = resolve_stt_mode()
    if not (mode and model):
        raise AiNotConfiguredError("Chưa cấu hình model nghe lại âm thanh")
    client = get_ai_client().with_options(timeout=MEDIA_TIMEOUT_SECONDS)
    if mode == "gemini_chat":
        ext = filename.rsplit(".", 1)[-1].lower() if "." in filename else "wav"
        fmt = ext if ext in ("wav", "mp3", "ogg", "m4a") else "wav"
        try:
            response = client.chat.completions.create(
                model=model,
                messages=[{
                    "role": "user",
                    "content": [
                        {"type": "text", "text": "请将这段普通话录音准确转写为简体中文，只输出听到的中文句子，不要解释。"},
                        {"type": "input_audio", "input_audio": {"data": base64.b64encode(audio).decode(), "format": fmt}},
                    ],
                }],
            )
            return (response.choices[0].message.content or "").strip() if response.choices else ""
        except OpenAIError as error:
            raise AiProviderError("Không gọi được model nghe Gemini") from error
        except Exception as error:
            raise AiProviderError("Lỗi kết nối model nghe Gemini") from error

    try:
        response = client.audio.transcriptions.create(
            model=model,
            file=(filename, audio),
            language="zh",
            prompt="以下是普通话录音，请用简体中文转写。",
        )
    except OpenAIError as error:
        raise AiProviderError("Không gọi được model nghe") from error
    except Exception as error:
        raise AiProviderError("Lỗi kết nối model nghe") from error
    return (getattr(response, "text", "") or "").strip()
