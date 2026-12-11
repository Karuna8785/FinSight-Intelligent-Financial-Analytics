"""Bounded backpressure queue with reject and drop-oldest overflow policies."""

from __future__ import annotations

from collections import deque
from typing import Generic, TypeVar

T = TypeVar("T")


class BackpressureQueue(Generic[T]):
    """Bounded FIFO queue supporting explicit backpressure overflow policies."""

    def __init__(self, maxsize: int = 100, policy: str = "reject") -> None:
        if maxsize < 1:
            raise ValueError("maxsize must be >= 1")
        if policy not in {"reject", "drop_oldest"}:
            raise ValueError(f"Unsupported policy: {policy!r}")
        self.maxsize = maxsize
        self.policy = policy
        self._items: deque[T] = deque()
        self.dropped_count = 0

    def push(self, item: T) -> bool:
        """Enqueue *item* according to overflow policy; return True if accepted."""
        if len(self._items) >= self.maxsize:
            if self.policy == "reject":
                self.dropped_count += 1
                return False
            self._items.popleft()
            self.dropped_count += 1
        self._items.append(item)
        return True

    def pop(self) -> T | None:
        """Dequeue oldest item or return None if empty."""
        return self._items.popleft() if self._items else None

    def __len__(self) -> int:
        return len(self._items)
