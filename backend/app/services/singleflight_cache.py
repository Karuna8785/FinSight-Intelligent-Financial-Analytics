"""Single-flight cache stampede coalescer for concurrent expensive recomputations."""

from __future__ import annotations

from collections.abc import Callable
import threading
from typing import Any


class SingleFlightGroup:
    """Coalesces concurrent calls for the same key into a single loader invocation."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._inflight: dict[str, threading.Event] = {}
        self._results: dict[str, Any] = {}

    def do(self, key: str, fn: Callable[[], Any]) -> Any:
        """Execute *fn* once per concurrent *key* flight and share the result."""
        with self._lock:
            if key in self._inflight:
                event = self._inflight[key]
                is_leader = False
            else:
                event = threading.Event()
                self._inflight[key] = event
                is_leader = True

        if not is_leader:
            event.wait()
            return self._results[key]

        try:
            res = fn()
            self._results[key] = res
            return res
        finally:
            with self._lock:
                self._inflight.pop(key, None)
                event.set()
