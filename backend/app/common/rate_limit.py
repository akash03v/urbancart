from collections import defaultdict, deque
from time import time

from fastapi import HTTPException, Request, status

from app.common.errors import error_body
from app.core.config import get_settings

_attempts: dict[str, deque[float]] = defaultdict(deque)


def reset_rate_limiter() -> None:
    _attempts.clear()


def enforce_auth_rate_limit(request: Request) -> None:
    settings = get_settings()
    client_host = request.client.host if request.client else "unknown"
    key = f"{client_host}:{request.url.path}"
    now = time()
    window_start = now - settings.auth_rate_limit_window_seconds
    bucket = _attempts[key]

    while bucket and bucket[0] < window_start:
        bucket.popleft()

    if len(bucket) >= settings.auth_rate_limit_attempts:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=error_body("RATE_LIMITED", "Too many authentication attempts. Please wait and try again."),
        )

    bucket.append(now)
