"""Tests for monthly customer cohort retention calculator."""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
import sys

BACKEND_DIR = Path(__file__).resolve().parents[2]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.services.cohort_retention import compute_cohort_retention  # noqa: E402


def test_compute_cohort_retention_matrix() -> None:
    txs = [
        {"customer_id": "C1", "transaction_time": datetime(2026, 10, 5, tzinfo=timezone.utc)},
        {"customer_id": "C1", "transaction_time": datetime(2026, 11, 10, tzinfo=timezone.utc)},
        {"customer_id": "C2", "transaction_time": datetime(2026, 10, 12, tzinfo=timezone.utc)},
    ]
    res = compute_cohort_retention(txs)
    assert res["cohort_count"] == 1
    oct_cohort = res["cohorts"]["2026-10"]
    assert oct_cohort["cohort_size"] == 2
    assert oct_cohort["retention_pct_by_month"][0] == 100.0
    assert oct_cohort["retention_pct_by_month"][1] == 50.0
