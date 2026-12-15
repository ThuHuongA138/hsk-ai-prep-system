"""Gọi Xiang có hạn mức ngày (dùng cho kết quả Kiểm tra vượt và lượt ôn Sổ tay; endpoint tự lưu lịch sử qua conversation_store).

- Bộ đếm hạn mức ngày và chống gửi dồn (cooldown 2 giây) giữ trong bộ nhớ.
- Gọi AI thông qua cổng tập trung `app.integrations.ai`.
"""
import threading
import time
from datetime import date

from app.integrations.ai import (
    AiNotConfiguredError,
    AiProviderError,
    XIANG_POST_CHECK_SYSTEM_PROMPT,
    ai_ready,
    chat_completion,
)

DEFAULT_DAILY_LIMIT = 60
DEFAULT_LIMIT_MSG = "Bạn đã dùng hết lượt hỏi Xiang hôm nay, mai hỏi tiếp nhé."
MIN_GAP_SECONDS = 2
MAX_TURNS = 10
MAX_CHARS = 500


class QuotaLimitError(Exception):
    def __init__(self, message: str, retry_after: int):
        super().__init__(message)
        self.message = message
        self.retry_after = retry_after


_lock = threading.Lock()
_usage: dict[str, list] = {}  # actor_key -> [ngày, số lượt, lần gọi cuối]
_busy: set[str] = set()


def _acquire(actor_key: str, daily: int, out_msg: str) -> None:
    now, today = time.monotonic(), date.today()
    with _lock:
        if actor_key in _busy:
            raise QuotaLimitError("Xiang đang trả lời câu trước, đợi chút nhé.", 2)
        day, count, last = _usage.get(actor_key, [today, 0, 0.0])
        if day != today:
            day, count = today, 0
        if count >= daily:
            raise QuotaLimitError(out_msg, 3600)
        if now - last < MIN_GAP_SECONDS:
            raise QuotaLimitError("Bạn hỏi hơi nhanh, thử lại sau vài giây.", MIN_GAP_SECONDS)
        _usage[actor_key] = [day, count + 1, now]
        _busy.add(actor_key)
        if len(_usage) > 5000:
            for key in [k for k, v in _usage.items() if v[0] != today]:
                _usage.pop(key, None)


def _release(actor_key: str) -> None:
    with _lock:
        _busy.discard(actor_key)


def clean_chat_history(history: list[dict], *, empty_msg: str = "Tin nhắn cuối phải là câu hỏi của người học") -> list[dict]:
    """Chuẩn hóa tối đa `MAX_TURNS` tin gần nhất, cắt `MAX_CHARS`; tin cuối phải là của học viên."""
    messages = []
    for m in history[-MAX_TURNS:]:
        content = str(m.get("noi_dung", "")).strip()[:MAX_CHARS]
        if content:
            messages.append({"role": "user" if m.get("vai") == "hoc_vien" else "assistant", "content": content})
    if not messages or messages[-1]["role"] != "user":
        raise ValueError(empty_msg)
    return messages


def ask_stateless_xiang(
    actor_key: str,
    context: str,
    history: list[dict],
    daily: int = DEFAULT_DAILY_LIMIT,
    out_msg: str | None = None,
    system_prompt: str | None = None,
) -> str:
    """actor_key: định danh học viên theo dạng 'hv:<id>'."""
    if not ai_ready():
        raise AiNotConfiguredError()
    messages = clean_chat_history(history)
    _acquire(actor_key, daily, out_msg or DEFAULT_LIMIT_MSG)
    try:
        base_prompt = system_prompt or XIANG_POST_CHECK_SYSTEM_PROMPT
        full_prompt = f"{base_prompt}\n\nNGỮ CẢNH HIỆN TẠI:\n{context}" if context else base_prompt
        return chat_completion(full_prompt, messages)
    finally:
        _release(actor_key)


ask = ask_stateless_xiang
