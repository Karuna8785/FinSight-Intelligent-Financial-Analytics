"""Tests for SQLAlchemy schema drift detector."""

from __future__ import annotations

from pathlib import Path
import sys

from sqlalchemy import create_engine, text

BACKEND_DIR = Path(__file__).resolve().parents[2]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.database.base import Base  # noqa: E402
from app.database.schema_drift import detect_schema_drift  # noqa: E402


def test_detect_schema_drift_clean_and_drifted() -> None:
    engine = create_engine("sqlite:///:memory:", future=True)
    try:
        empty_report = detect_schema_drift(engine)
        assert empty_report["has_drift"] is True
        assert "transactions" in empty_report["missing_tables"]

        Base.metadata.create_all(bind=engine)
        clean_report = detect_schema_drift(engine)
        assert clean_report["has_drift"] is False
        assert clean_report["missing_tables"] == []

        with engine.begin() as conn:
            conn.execute(text("CREATE TABLE rogue_temp_table (id INTEGER PRIMARY KEY)"))
        drifted_report = detect_schema_drift(engine)
        assert drifted_report["has_drift"] is True
        assert drifted_report["extra_tables"] == ["rogue_temp_table"]
    finally:
        engine.dispose()
