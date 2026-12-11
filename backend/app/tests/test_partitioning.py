"""Unit tests for PostgreSQL monthly partitioning DDL and retention planning."""

from __future__ import annotations

from datetime import date
from pathlib import Path
import sys

import pytest

BACKEND_DIR = Path(__file__).resolve().parents[2]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.database.partitioning import (  # noqa: E402
    build_monthly_partition_specs,
    build_partition_retention_plan,
    generate_partitioned_parent_ddl,
)


def test_monthly_partition_specs_across_year_boundary() -> None:
    specs = build_monthly_partition_specs("transactions", 2026, 11, 3)
    assert [s.partition_name for s in specs] == [
        "transactions_p2026_11",
        "transactions_p2026_12",
        "transactions_p2027_01",
    ]
    assert specs[1].range_start == "2026-12-01"
    assert specs[1].range_end == "2027-01-01"
    assert "PARTITION OF transactions_partitioned" in specs[2].ddl
    assert "FOR VALUES FROM ('2027-01-01') TO ('2027-02-01')" in specs[2].ddl


def test_parent_partition_ddl_and_validation() -> None:
    ddl = generate_partitioned_parent_ddl("audit_logs")
    assert "CREATE TABLE IF NOT EXISTS audit_logs_partitioned" in ddl
    assert "PARTITION BY RANGE (created_at)" in ddl

    with pytest.raises(ValueError, match="Invalid SQL identifier"):
        build_monthly_partition_specs("transactions; DROP TABLE users;--", 2026, 1, 1)

    with pytest.raises(ValueError, match="start_month"):
        build_monthly_partition_specs("transactions", 2026, 13, 1)


def test_partition_retention_plan_identifies_expired_partitions() -> None:
    existing = [
        "transactions_p2025_06",
        "transactions_p2026_09",
        "transactions_p2026_10",
        "transactions_p2026_11",
        "transactions_p2026_12",
        "unrelated_table_p2020_01",
    ]
    plan = build_partition_retention_plan(
        "transactions",
        existing,
        keep_months=3,
        reference_date=date(2026, 12, 11),
    )
    assert plan["drop_candidates"] == ["transactions_p2025_06", "transactions_p2026_09"]
    assert plan["retained"] == [
        "transactions_p2026_10",
        "transactions_p2026_11",
        "transactions_p2026_12",
    ]
    assert plan["drop_ddl"] == [
        "DROP TABLE IF EXISTS transactions_p2025_06;",
        "DROP TABLE IF EXISTS transactions_p2026_09;",
    ]
