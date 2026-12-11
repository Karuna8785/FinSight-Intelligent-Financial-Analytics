"""Tests for database maintenance SQL planner."""

from __future__ import annotations

from pathlib import Path
import sys

import pytest

BACKEND_DIR = Path(__file__).resolve().parents[2]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.database.maintenance_planner import build_maintenance_plan  # noqa: E402


def test_maintenance_plan_postgresql_and_sqlite() -> None:
    counts = {"transactions": 5000, "customers": 150, "roles": 4}
    pg_plan = build_maintenance_plan("postgresql", counts)
    assert pg_plan == ["ANALYZE customers;", "VACUUM (ANALYZE) transactions;"]

    sq_plan = build_maintenance_plan("sqlite", counts)
    assert sq_plan == ["ANALYZE customers;", "ANALYZE transactions;", "VACUUM;"]

    with pytest.raises(ValueError, match="Unsupported dialect"):
        build_maintenance_plan("mysql", counts)
