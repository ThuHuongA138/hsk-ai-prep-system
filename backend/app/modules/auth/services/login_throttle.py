"""Chặn dò mật khẩu khi đăng nhập: đếm số lần đăng nhập SAI trong 15 phút gần nhất.

- Theo email (đã chuẩn hóa): tối đa 5 lần sai / 15 phút.
- Theo địa chỉ IP: tối đa 20 lần sai / 15 phút (một máy thử nhiều email khác nhau).
- Đăng nhập đúng thì xóa bộ đếm của email đó.
Dữ liệu giữ trong bộ nhớ tiến trình backend (giống bộ đếm gửi email xác thực):
khởi động lại máy chủ thì bộ đếm về 0; chỉ chính xác khi chạy một tiến trình uvicorn.
"""
import time
from collections import defaultdict, deque
from threading import Lock

EMAIL_LIMIT = 5
IP_LIMIT = 20
WINDOW_SECONDS = 15 * 60

_lock = Lock()
_by_email: dict[str, deque] = defaultdict(deque)
_by_ip: dict[str, deque] = defaultdict(deque)


def _prune(q: deque, now: float) -> None:
    while q and q[0] <= now - WINDOW_SECONDS:
        q.popleft()


def retry_after_seconds(email: str, ip: str) -> int | None:
    """Trả số giây phải chờ nếu email hoặc IP đã vượt giới hạn, ngược lại trả None."""
    now = time.monotonic()
    waits = []
    with _lock:
        for store, key, limit in ((_by_email, email, EMAIL_LIMIT), (_by_ip, ip, IP_LIMIT)):
            q = store.get(key)
            if not q:
                continue
            _prune(q, now)
            if len(q) >= limit:
                waits.append(int(q[0] + WINDOW_SECONDS - now) + 1)
    return max(waits) if waits else None


def record_failure(email: str, ip: str) -> None:
    now = time.monotonic()
    with _lock:
        _by_email[email].append(now)
        _by_ip[ip].append(now)


def reset(email: str) -> None:
    with _lock:
        _by_email.pop(email, None)
