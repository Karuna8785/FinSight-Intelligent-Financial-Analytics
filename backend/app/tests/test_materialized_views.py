"""Tests for PostgreSQL materialized KPI view DDL and portable KPI snapshot."""

from __future__ import annotations

from pathlib import Path
import sys

import pytest
from sqlalchemy.orm import Session

BACKEND_DIR = Path(__file__).resolve().parents[2]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.database.materialized_views import (  # noqa: E402
    EXECUTIVE_MATERIALIZED_VIEWS,
    compute_executive_kpi_snapshot,
    get_materialized_view_ddl,
    get_refresh_statements,
)


def test_materialized_view_ddl_and_refresh_statements() -> None:
    statements = get_materialized_view_ddl()
    assert len(statements) == len(EXECUTIVE_MATERIALIZED_VIEWS) * 2
    assert any("CREATE MATERIALIZED VIEW IF NOT EXISTS mv_daily_transaction_kpis" in s for s in statements)
    assert any("CREATE UNIQUE INDEX IF NOT EXISTS ux_mv_merchant_risk_cat" in s for s in statements)

    concurrent_refresh = get_refresh_statements(concurrent=True)
    assert all("REFRESH MATERIALIZED VIEW CONCURRENTLY " in stmt for stmt in concurrent_refresh)

    blocking_refresh = get_refresh_statements(concurrent=False)
    assert all("CONCURRENTLY" not in stmt for stmt in blocking_refresh)

    with pytest.raises(ValueError, match="Unknown materialized view"):
        get_materialized_view_ddl("mv_does_not_exist")


def test_compute_executive_kpi_snapshot_on_seeded_db(db_session: Session) -> None:
    snapshot = compute_executive_kpi_snapshot(db_session)
    assert len(snapshot["daily_transaction_kpis"]) > 0
    assert len(snapshot["merchant_risk_summary"]) > 0
    total_tx = sum(int(item["total_count"]) for item in snapshot["daily_transaction_kpis"])
    assert total_tx == 180
