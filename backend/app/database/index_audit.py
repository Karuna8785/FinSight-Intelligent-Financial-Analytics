"""Database composite index verification utilities."""

from __future__ import annotations

from dataclasses import dataclass

from sqlalchemy import inspect
from sqlalchemy.engine import Engine


@dataclass(frozen=True)
class CompositeIndexSpec:
    """Expected composite index definition."""

    name: str
    table: str
    columns: tuple[str, ...]


COMPOSITE_INDEX_SPECS: tuple[CompositeIndexSpec, ...] = (
    CompositeIndexSpec(
        name="ix_transactions_country_currency",
        table="transactions",
        columns=("country", "original_currency"),
    ),
    CompositeIndexSpec(
        name="ix_transactions_channel_time",
        table="transactions",
        columns=("channel", "transaction_time"),
    ),
    CompositeIndexSpec(
        name="ix_investigations_status_priority",
        table="investigations",
        columns=("status", "priority"),
    ),
    CompositeIndexSpec(
        name="ix_investigations_assigned_status",
        table="investigations",
        columns=("assigned_to_id", "status"),
    ),
    CompositeIndexSpec(
        name="ix_payment_records_gateway_status",
        table="payment_records",
        columns=("gateway_name", "settlement_status"),
    ),
    CompositeIndexSpec(
        name="ix_reconciliation_batch_status",
        table="reconciliation_results",
        columns=("batch_id", "match_status"),
    ),
)


def audit_composite_indexes(engine: Engine) -> dict[str, object]:
    """Inspect *engine* and report which expected composite indexes are present or missing."""
    inspector = inspect(engine)
    existing_tables = set(inspector.get_table_names())
    table_indexes: dict[str, set[str]] = {}
    for spec in COMPOSITE_INDEX_SPECS:
        if spec.table not in table_indexes:
            if spec.table in existing_tables:
                table_indexes[spec.table] = {
                    idx["name"] for idx in inspector.get_indexes(spec.table) if idx.get("name")
                }
            else:
                table_indexes[spec.table] = set()

    present: list[str] = []
    missing: list[str] = []
    for spec in COMPOSITE_INDEX_SPECS:
        if spec.name in table_indexes[spec.table]:
            present.append(spec.name)
        else:
            missing.append(spec.name)

    total = len(COMPOSITE_INDEX_SPECS)
    coverage_pct = round((len(present) / total) * 100.0, 2) if total else 100.0
    return {
        "total_expected": total,
        "present_count": len(present),
        "missing_count": len(missing),
        "coverage_pct": coverage_pct,
        "present": present,
        "missing": missing,
    }
