"""Graceful shutdown hook coordinator for draining workers and DB pools."""

from __future__ import annotations

from collections.abc import Callable


class ShutdownCoordinator:
    """Executes registered cleanup hooks in LIFO order during shutdown."""

    def __init__(self) -> None:
        self._hooks: list[tuple[str, Callable[[], None]]] = []
        self.draining = False

    def register(self, name: str, hook: Callable[[], None]) -> None:
        """Register a named shutdown callback."""
        self._hooks.append((name, hook))

    def shutdown(self) -> dict[str, list[str]]:
        """Mark draining and invoke registered hooks in reverse registration order."""
        self.draining = True
        succeeded: list[str] = []
        failed: list[str] = []
        for name, hook in reversed(self._hooks):
            try:
                hook()
                succeeded.append(name)
            except Exception:
                failed.append(name)
        return {"succeeded": succeeded, "failed": failed}
