"""Declarative financial data retention policy evaluator."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Any


@dataclass(frozen=True)
class RetentionRule:
    """Retention policy rule for a financial table."""

    table_name: str
    retention_days: int
    action: str  # "archive" | "purge" | "retain_immutable"
    compliance_hold: bool = False


DEFAULT_RETENTION_RULES: dict[str, RetentionRule] = {
    "transactions": RetentionRule("transactions", retention_days=2555, action="archive"),
    "audit_logs": RetentionRule(
        "audit_logs", retention_days=3650, action="retain_immutable", compliance_hold=True
    ),
    "fraud_predictions": RetentionRule("fraud_predictions", retention_days=730, action="purge"),
    "payment_records": RetentionRule("payment_records", retention_days=2555, action="archive"),
}


def evaluate_retention_policy(
    table_name: str,
    record_timestamp: datetime,
    now: datetime | None = None,
    rules: dict[str, RetentionRule] | None = None,
) -> dict[str, Any]:
    """Evaluate whether a record in *table_name* is eligible for archival or purge."""
    active_rules = rules or DEFAULT_RETENTION_RULES
    rule = active_rules.get(table_name)
    if rule is None:
        raise ValueError(f"No retention rule defined for table: {table_name!r}")

    ref_now = now or datetime.now(timezone.utc)
    ts = (
        record_timestamp.replace(tzinfo=timezone.utc)
        if record_timestamp.tzinfo is None
        else record_timestamp
    )
    cutoff = ref_now - timedelta(days=rule.retention_days)
    is_expired = ts < cutoff
    eligible = is_expired and not rule.compliance_hold and rule.action != "retain_immutable"
    return {
        "table_name": table_name,
        "action": rule.action,
        "compliance_hold": rule.compliance_hold,
        "is_expired": is_expired,
        "eligible_for_execution": eligible,
        "cutoff_utc": cutoff.isoformat(),
    }
