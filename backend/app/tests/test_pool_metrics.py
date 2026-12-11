"""Unit tests for SQLAlchemy connection pool metrics collector."""

from __future__ import annotations

from pathlib import Path
import sys

from sqlalchemy import create_engine
from sqlalchemy.pool import NullPool, QueuePool

BACKEND_DIR = Path(__file__).resolve().parents[2]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.database.pool_metrics import collect_pool_metrics  # noqa: E402


def test_collect_pool_metrics_for_queue_pool_and_null_pool(tmp_path: Path) -> None:
    db_file = tmp_path / "pool_test.db"
    queue_engine = create_engine(
        f"sqlite:///{db_file.as_posix()}",
        poolclass=QueuePool,
        pool_size=4,
        max_overflow=2,
        future=True,
    )
    try:
        idle = collect_pool_metrics(queue_engine)
        assert idle["pool_class"] == "QueuePool"
        assert idle["pool_size"] == 4
        assert idle["checked_out"] == 0
        assert idle["utilization_pct"] == 0.0

        with queue_engine.connect():
            active = collect_pool_metrics(queue_engine)
            assert active["checked_out"] == 1
            assert active["utilization_pct"] == 25.0
    finally:
        queue_engine.dispose()

    null_engine = create_engine(
        f"sqlite:///{db_file.as_posix()}",
        poolclass=NullPool,
        future=True,
    )
    try:
        null_metrics = collect_pool_metrics(null_engine)
        assert null_metrics["pool_class"] == "NullPool"
        assert null_metrics["pool_size"] is None
        assert null_metrics["utilization_pct"] == 0.0
    finally:
        null_engine.dispose()
