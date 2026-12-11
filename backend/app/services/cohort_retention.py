"""Monthly customer cohort retention matrix calculator."""

from __future__ import annotations

from collections import defaultdict
from datetime import datetime
from typing import Any


def _month_index(dt: datetime) -> int:
    return dt.year * 12 + (dt.month - 1)


def compute_cohort_retention(transactions: list[dict[str, Any]]) -> dict[str, Any]:
    """Compute monthly cohort retention rates from customer transaction history."""
    first_month: dict[str, int] = {}
    first_label: dict[str, str] = {}
    active_months: dict[str, set[int]] = defaultdict(set)

    for tx in transactions:
        cid = str(tx["customer_id"])
        dt: datetime = tx["transaction_time"]
        m_idx = _month_index(dt)
        active_months[cid].add(m_idx)
        if cid not in first_month or m_idx < first_month[cid]:
            first_month[cid] = m_idx
            first_label[cid] = dt.strftime("%Y-%m")

    cohort_customers: dict[str, list[str]] = defaultdict(list)
    for cid, label in first_label.items():
        cohort_customers[label].append(cid)

    matrix: dict[str, dict[str, Any]] = {}
    for cohort_label, cids in sorted(cohort_customers.items()):
        base_m = first_month[cids[0]]
        max_offset = max(max(active_months[c]) - base_m for c in cids)
        rates: dict[int, float] = {}
        for offset in range(max_offset + 1):
            retained = sum(1 for c in cids if (base_m + offset) in active_months[c])
            rates[offset] = round((retained / len(cids)) * 100.0, 2)
        matrix[cohort_label] = {"cohort_size": len(cids), "retention_pct_by_month": rates}

    return {"cohort_count": len(matrix), "cohorts": matrix}
