"""
Security utilities for Reset Path 2.0:
- Sliding-window rate limiting
- Prompt injection neutralization for untrusted repo/JD text
- Input validation helpers
"""
import re
import time
from collections import defaultdict, deque
from typing import Deque, Dict
from fastapi import HTTPException, Request

from backend.config import get_settings

INJECTION_PATTERNS = [
    re.compile(r"(?i)ignore\s+(all\s+)?(previous|prior|above)\s+instructions"),
    re.compile(r"(?i)disregard\s+(all\s+)?(previous|prior|system)\s+instructions"),
    re.compile(r"(?i)you\s+are\s+now\s+(a|an)\s+"),
    re.compile(r"<\|im_start\|>|<\|im_end\|>|\[INST\]|\[/INST\]"),
]


def sanitize_untrusted_text(text: str, max_length: int = 12000) -> str:
    """Neutralize common prompt-injection markers in untrusted repo or JD data."""
    if not text:
        return ""
    cleaned = text[:max_length]
    for pattern in INJECTION_PATTERNS:
        cleaned = pattern.sub("[FILTERED_UNTRUSTED_DIRECTIVE]", cleaned)
    return cleaned


def wrap_untrusted_data(label: str, text: str) -> str:
    safe = sanitize_untrusted_text(text)
    return f"<untrusted_{label}>\n{safe}\n</untrusted_{label}>"


class SlidingWindowRateLimiter:
    def __init__(self, max_requests_per_minute: int | None = None):
        self.max_requests = max_requests_per_minute or get_settings().rate_limit_per_minute
        self._hits: Dict[str, Deque[float]] = defaultdict(deque)

    def check(self, key: str) -> None:
        now = time.monotonic()
        window_start = now - 60.0
        q = self._hits[key]
        while q and q[0] < window_start:
            q.popleft()
        if len(q) >= self.max_requests:
            raise HTTPException(
                status_code=429,
                detail=f"Rate limit exceeded ({self.max_requests} requests/minute). Please retry shortly.",
            )
        q.append(now)


_rate_limiter = SlidingWindowRateLimiter()


async def enforce_rate_limit(request: Request) -> None:
    if request.url.path == "/api/v2/health":
        return
    client_ip = request.client.host if request.client else "unknown"
    _rate_limiter.check(client_ip)
