"""Tests for graceful shutdown hook coordinator."""

from __future__ import annotations

from pathlib import Path
import sys

BACKEND_DIR = Path(__file__).resolve().parents[2]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.core.shutdown_coordinator import ShutdownCoordinator  # noqa: E402


def test_shutdown_coordinator_runs_lifo_and_isolates_errors() -> None:
    order: list[str] = []
    coord = ShutdownCoordinator()
    coord.register("db_pool", lambda: order.append("db_pool"))
    coord.register("broken", lambda: (_ for _ in ()).throw(RuntimeError("boom")))
    coord.register("worker", lambda: order.append("worker"))

    res = coord.shutdown()
    assert coord.draining is True
    assert order == ["worker", "db_pool"]
    assert res["succeeded"] == ["worker", "db_pool"]
    assert res["failed"] == ["broken"]
