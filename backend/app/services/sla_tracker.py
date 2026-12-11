"""Investigation SLA breach and escalation tracker."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

PRIORITY_SLA_HOURS: dict[str, float] = {
    "critical": 4.0,
    "high": 24.0,
    "medium": 72.0,
    "low": 120.0,
}


def evaluate_investigation_slas(
    investigations: list[dict[str, Any]],
    now: datetime | None = None,
) -> dict[str, Any]:
    """Evaluate open investigation ages against priority SLA thresholds."""
    ref = now or datetime.now(timezone.utc)
    if ref.tzinfo is None:
        ref = ref.replace(tzinfo=timezone.utc)

    breached: list[dict[str, Any]] = []
    at_risk: list[dict[str, Any]] = []

    for inv in investigations:
        if inv.get("status") in {"resolved", "closed"}:
            continue
        created = inv["created_at"]
        if created.tzinfo is None:
            created = created.replace(tzinfo=timezone.utc)
        age_hours = round((ref - created).total_seconds() / 3600.0, 2)
        priority = str(inv.get("priority", "medium")).lower()
        sla_hours = PRIORITY_SLA_HOURS.get(priority, 72.0)

        entry = {
            "case_number": inv["case_number"],
            "priority": priority,
            "age_hours": age_hours,
            "sla_hours": sla_hours,
        }
        if age_hours > sla_hours:
            breached.append(entry)
        elif age_hours >= sla_hours * 0.8:
            at_risk.append(entry)

    return {
        "breached_count": len(breached),
        "at_risk_count": len(at_risk),
        "breached": breached,
        "at_risk": at_risk,
    }
