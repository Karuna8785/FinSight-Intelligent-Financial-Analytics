"""In-memory TTL KPI cache layer with invalidation and hit/miss telemetry."""

from __future__ import annotations

import time
from typing import Any


class KPICache:
    """Thread-safe-style TTL cache for expensive executive KPI aggregations."""

    def __init__(self, default_ttl_seconds: float = 60.0) -> None:
        self.default_ttl_seconds = default_ttl_seconds
        self._store: dict[str, tuple[float, Any]] = {}
        self.hits = 0
        self.misses = 0

    def get(self, key: str, now: float | None = None) -> Any | None:
        """Return cached value if present and unexpired, else None."""
        ts = now if now is not None else time.monotonic()
        entry = self._store.get(key)
        if entry is None:
            self.misses += 1
            return None
        expires_at, value = entry
        if ts >= expires_at:
            del self._store[key]
            self.misses += 1
            return None
        self.hits += 1
        return value

    def set(self, key: str, value: Any, ttl_seconds: float | None = None, now: float | None = None) -> None:
        """Store *value* under *key* for *ttl_seconds*."""
        ts = now if now is not None else time.monotonic()
        ttl = ttl_seconds if ttl_seconds is not None else self.default_ttl_seconds
        self._store[key] = (ts + ttl, value)

    def invalidate(self, key: str) -> None:
        """Remove *key* from cache if present."""
        self._store.pop(key, None)

    def stats(self) -> dict[str, Any]:
        """Return cache hit/miss counts and hit rate."""
        total = self.hits + self.misses
        return {
            "hits": self.hits,
            "misses": self.misses,
            "hit_rate_pct": round((self.hits / total) * 100.0, 2) if total else 0.0,
            "entries": len(self._store),
        }
