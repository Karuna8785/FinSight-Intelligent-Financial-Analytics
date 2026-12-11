"""Sliding-window idempotent streaming event deduplicator."""

from __future__ import annotations

import time


class EventDeduplicator:
    """Tracks recently seen event IDs within a configurable TTL window."""

    def __init__(self, window_seconds: float = 300.0) -> None:
        self.window_seconds = window_seconds
        self._seen: dict[str, float] = {}

    def is_duplicate(self, event_id: str, now: float | None = None) -> bool:
        """Return True if *event_id* was already seen inside the active window."""
        ts = now if now is not None else time.monotonic()
        self._evict_expired(ts)
        if event_id in self._seen:
            return True
        self._seen[event_id] = ts + self.window_seconds
        return False

    def _evict_expired(self, ts: float) -> None:
        expired = [k for k, exp in self._seen.items() if ts >= exp]
        for k in expired:
            del self._seen[k]
