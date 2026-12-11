"""Unit tests for read-replica database routing and fallback."""

from __future__ import annotations

from pathlib import Path
import sys

from sqlalchemy import text

BACKEND_DIR = Path(__file__).resolve().parents[2]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.database.replica_router import ReplicaRouter  # noqa: E402


def test_replica_router_routes_reads_to_healthy_replica(tmp_path: Path) -> None:
    primary_db = tmp_path / "primary.db"
    replica_db = tmp_path / "replica.db"
    router = ReplicaRouter(
        primary_url=f"sqlite:///{primary_db.as_posix()}",
        replica_url=f"sqlite:///{replica_db.as_posix()}",
    )
    try:
        with router.write_session() as wdb:
            wdb.execute(text("CREATE TABLE marker (id INTEGER PRIMARY KEY, label TEXT)"))
            wdb.execute(text("INSERT INTO marker (id, label) VALUES (1, 'primary')"))
            wdb.commit()

        with router.replica_engine.begin() as conn:  # type: ignore[union-attr]
            conn.execute(text("CREATE TABLE marker (id INTEGER PRIMARY KEY, label TEXT)"))
            conn.execute(text("INSERT INTO marker (id, label) VALUES (1, 'replica')"))

        status = router.routing_status()
        assert status["primary_healthy"] is True
        assert status["replica_configured"] is True
        assert status["replica_healthy"] is True
        assert status["active_read_target"] == "replica"

        with router.read_session() as rdb:
            label = rdb.execute(text("SELECT label FROM marker WHERE id = 1")).scalar_one()
            assert label == "replica"
    finally:
        router.dispose()


def test_replica_router_falls_back_to_primary_when_unconfigured_or_unhealthy(tmp_path: Path) -> None:
    primary_db = tmp_path / "primary_only.db"
    router = ReplicaRouter(primary_url=f"sqlite:///{primary_db.as_posix()}", replica_url=None)
    try:
        status = router.routing_status()
        assert status["replica_configured"] is False
        assert status["active_read_target"] == "primary"

        # Simulate unhealthy replica
        router_bad = ReplicaRouter(
            primary_url=f"sqlite:///{primary_db.as_posix()}",
            replica_url=f"sqlite:///{(tmp_path / 'missing_dir' / 'replica.db').as_posix()}",
        )
        try:
            bad_status = router_bad.routing_status()
            assert bad_status["replica_configured"] is True
            assert bad_status["replica_healthy"] is False
            assert bad_status["active_read_target"] == "primary"
        finally:
            router_bad.dispose()
    finally:
        router.dispose()
