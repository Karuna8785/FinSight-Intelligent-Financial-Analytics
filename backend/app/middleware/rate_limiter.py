"""Sliding-window rate limiter middleware with configurable window and exclusions."""

from __future__ import annotations

from collections import defaultdict, deque
import threading
import time

from fastapi import Request, status
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.types import ASGIApp


class SlidingWindowRateLimiter:
    """Thread-safe sliding-window counter per client key."""

    def __init__(self, max_requests: int = 240, window_seconds: int = 60) -> None:
        self.max_requests = max(1, max_requests)
        self.window_seconds = max(1, window_seconds)
        self._buckets: dict[str, deque[float]] = defaultdict(deque)
        self._lock = threading.Lock()

    def check(self, key: str, now: float | None = None) -> tuple[bool, int, int]:
        """Return (allowed, remaining, retry_after_seconds)."""
        ts = time.monotonic() if now is None else now
        cutoff = ts - self.window_seconds

        with self._lock:
            dq = self._buckets[key]
            while dq and dq[0] <= cutoff:
                dq.popleft()

            if len(dq) >= self.max_requests:
                retry_after = max(1, int(self.window_seconds - (ts - dq[0])) + 1)
                return False, 0, retry_after

            dq.append(ts)
            remaining = max(0, self.max_requests - len(dq))
            return True, remaining, 0


class RateLimitMiddleware(BaseHTTPMiddleware):
    """Apply sliding-window rate limiting across API routes."""

    def __init__(
        self,
        app: ASGIApp,
        *,
        max_requests: int = 240,
        window_seconds: int = 60,
        excluded_paths: tuple[str, ...] = ("/health", "/health/live", "/health/ready", "/docs", "/openapi.json"),
    ) -> None:
        super().__init__(app)
        self.limiter = SlidingWindowRateLimiter(
            max_requests=max_requests,
            window_seconds=window_seconds,
        )
        self.excluded_paths = excluded_paths

    async def dispatch(self, request: Request, call_next):
        if request.url.path in self.excluded_paths:
            return await call_next(request)

        forwarded = request.headers.get("x-forwarded-for")
        client_ip = forwarded.split(",")[0].strip() if forwarded else (request.client.host if request.client else "127.0.0.1")
        api_key = request.headers.get("x-api-key")
        bucket_key = f"key:{api_key[:16]}" if api_key else f"ip:{client_ip}"

        allowed, remaining, retry_after = self.limiter.check(bucket_key)
        if not allowed:
            return JSONResponse(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                content={
                    "detail": "Rate limit exceeded. Retry after the reset window.",
                    "retry_after_seconds": retry_after,
                },
                headers={
                    "Retry-After": str(retry_after),
                    "X-RateLimit-Limit": str(self.limiter.max_requests),
                    "X-RateLimit-Remaining": "0",
                },
            )

        response = await call_next(request)
        response.headers["X-RateLimit-Limit"] = str(self.limiter.max_requests)
        response.headers["X-RateLimit-Remaining"] = str(remaining)
        return response
