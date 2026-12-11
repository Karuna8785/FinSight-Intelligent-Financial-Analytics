"""Regulatory filing deadline and SAR 30-day statutory clock tracker."""

from __future__ import annotations

from datetime import date, timedelta
from typing import Any


def compute_sar_filing_deadlines(
    detections: list[dict[str, Any]],
    today: date | None = None,
    statutory_days: int = 30,
) -> list[dict[str, Any]]:
    """Compute SAR filing deadlines and remaining days from detection date."""
    ref = today or date.today()
    results: list[dict[str, Any]] = []
    for item in detections:
        detected_on: date = item["detected_on"]
        deadline = detected_on + timedelta(days=statutory_days)
        days_remaining = (deadline - ref).days
        status = (
            "overdue"
            if days_remaining < 0
            else ("urgent" if days_remaining <= 5 else "on_track")
        )
        results.append(
            {
                "case_number": item["case_number"],
                "deadline": deadline.isoformat(),
                "days_remaining": days_remaining,
                "status": status,
            }
        )
    return sorted(results, key=lambda r: r["days_remaining"])
