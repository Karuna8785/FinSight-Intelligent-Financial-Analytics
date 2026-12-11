"""Write-through cache wrapper synchronized with a backing store."""

from __future__ import annotations

from typing import Any


class WriteThroughCache:
    """Keeps an in-memory cache synchronized with a backing dictionary/store."""

    def __init__(self, backing_store: dict[str, Any]) -> None:
        self._backing = backing_store
        self._cache: dict[str, Any] = {}

    def get(self, key: str) -> Any | None:
        """Read from cache, falling back to backing store on miss."""
        if key in self._cache:
            return self._cache[key]
        if key in self._backing:
            self._cache[key] = self._backing[key]
            return self._cache[key]
        return None

    def put(self, key: str, value: Any) -> None:
        """Write synchronously to both backing store and cache."""
        self._backing[key] = value
        self._cache[key] = value
