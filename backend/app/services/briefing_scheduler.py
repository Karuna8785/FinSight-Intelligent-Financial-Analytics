"""Executive scheduled briefing builder for periodic financial risk summaries."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any


def build_executive_briefing(
    period_label: str,
    total_volume_usd: float,
    fraud_rate_pct: float,
    open_investigations: int,
    chargeback_recovery_usd: float,
) -> dict[str, Any]:
    """Generate a structured executive briefing payload and Markdown summary."""
    generated_at = datetime.now(timezone.utc).isoformat()
    risk_posture = "elevated" if fraud_rate_pct >= 2.0 or open_investigations >= 10 else "nominal"
    markdown = (
        f"# FinSight Executive Briefing — {period_label}\n\n"
        f"- **Generated (UTC)**: {generated_at}\n"
        f"- **Risk Posture**: {risk_posture.upper()}\n"
        f"- **Total Volume (USD)**: ${total_volume_usd:,.2f}\n"
        f"- **Fraud Rate**: {fraud_rate_pct:.2f}%\n"
        f"- **Open Investigations**: {open_investigations}\n"
        f"- **Chargeback Recovered (USD)**: ${chargeback_recovery_usd:,.2f}\n"
    )
    return {
        "period_label": period_label,
        "risk_posture": risk_posture,
        "generated_at_utc": generated_at,
        "markdown": markdown,
    }
