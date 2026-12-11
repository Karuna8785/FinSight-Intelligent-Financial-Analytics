"""Tests for SQLAlchemy query execution plan analyzer."""

from __future__ import annotations

from pathlib import Path
import sys

from sqlalchemy import select
from sqlalchemy.orm import Session

BACKEND_DIR = Path(__file__).resolve().parents[2]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.database.query_plan import explain_query_plan  # noqa: E402
from app.models.transaction import Transaction  # noqa: E402


def test_explain_query_plan_detects_index_vs_scan(db_session: Session) -> None:
    indexed_stmt = select(Transaction).where(Transaction.customer_id == 1)
    indexed_plan = explain_query_plan(db_session, indexed_stmt)
    assert indexed_plan["dialect"] == "sqlite"
    assert indexed_plan["uses_index"] is True
    assert indexed_plan["full_table_scan"] is False
    assert len(indexed_plan["plan_steps"]) >= 1

    unindexed_stmt = select(Transaction).where(Transaction.merchant_name == "Merchant-001")
    scan_plan = explain_query_plan(db_session, unindexed_stmt)
    assert scan_plan["full_table_scan"] is True
    assert scan_plan["uses_index"] is False
