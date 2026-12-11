"""Bounded LRU cache for ML feature vectors and customer risk embeddings."""

from __future__ import annotations

from collections import OrderedDict
from typing import Any


class LRUFeatureCache:
    """Fixed-capacity LRU cache evicting least-recently-used entries."""

    def __init__(self, max_entries: int = 1024) -> None:
        if max_entries < 1:
            raise ValueError("max_entries must be >= 1")
        self.max_entries = max_entries
        self._data: OrderedDict[str, dict[str, Any]] = OrderedDict()

    def get(self, key: str) -> dict[str, Any] | None:
        """Retrieve *key* and mark as most-recently-used."""
        if key not in self._data:
            return None
        self._data.move_to_end(key)
        return self._data[key]

    def put(self, key: str, features: dict[str, Any]) -> None:
        """Insert or update *key*, evicting oldest entry if at capacity."""
        if key in self._data:
            self._data.move_to_end(key)
        self._data[key] = features
        if len(self._data) > self.max_entries:
            self._data.popitem(last=False)

    def __len__(self) -> int:
        return len(self._data)
