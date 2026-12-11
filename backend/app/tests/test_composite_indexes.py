"""Tests for Alembic composite index migration and index audit utility."""

from __future__ import annotations

from pathlib import Path
import sys

from alembic import command
from alembic.config import Config
import pytest
from sqlalchemy import create_engine

BACKEND_DIR = Path(__file__).resolve().parents[2]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.core.config import Settings, get_settings  # noqa: E402
from app.database.index_audit import COMPOSITE_INDEX_SPECS, audit_composite_indexes  # noqa: E402


def _alembic_config(db_url: str) -> Config:
    cfg = Config(str(BACKEND_DIR / "alembic.ini"))
    cfg.set_main_option("script_location", str(BACKEND_DIR / "alembic"))
    cfg.set_main_option("sqlalchemy.url", db_url)
    return cfg


def test_composite_indexes_migration_upgrade_and_downgrade(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    db_file = tmp_path / "indexes_test.db"
    db_url = f"sqlite:///{db_file.as_posix()}"
    monkeypatch.setattr("app.core.config.get_settings", lambda: Settings(database_url=db_url))
    cfg = _alembic_config(db_url)
    engine = create_engine(db_url, future=True)
    try:
        command.upgrade(cfg, "0001_initial_schema")
        before = audit_composite_indexes(engine)
        assert before["present_count"] == 0
        assert before["missing_count"] == len(COMPOSITE_INDEX_SPECS)

        command.upgrade(cfg, "0002_composite_indexes")
        after_upgrade = audit_composite_indexes(engine)
        assert after_upgrade["present_count"] == len(COMPOSITE_INDEX_SPECS)
        assert after_upgrade["missing_count"] == 0
        assert after_upgrade["coverage_pct"] == 100.0

        command.downgrade(cfg, "0001_initial_schema")
        after_downgrade = audit_composite_indexes(engine)
        assert after_downgrade["present_count"] == 0
        assert after_downgrade["missing_count"] == len(COMPOSITE_INDEX_SPECS)
    finally:
        engine.dispose()
        monkeypatch.undo()
        get_settings.cache_clear()
