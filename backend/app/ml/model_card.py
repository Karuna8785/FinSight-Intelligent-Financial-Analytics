"""Structured ML model card generator for FinSight fraud & risk models."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any


def generate_model_card(
    model_name: str,
    version: str,
    metrics: dict[str, float],
    features: list[str],
    intended_use: str = "Real-time transaction fraud risk scoring and analyst triage.",
) -> dict[str, Any]:
    """Build structured JSON and Markdown model card documentation."""
    generated_at = datetime.now(timezone.utc).isoformat()
    metric_lines = "\n".join(f"- **{k}**: {v}" for k, v in sorted(metrics.items()))
    feature_lines = ", ".join(f"`{f}`" for f in features)
    markdown = (
        f"# Model Card: {model_name} ({version})\n\n"
        f"- **Generated (UTC)**: {generated_at}\n"
        f"- **Intended Use**: {intended_use}\n\n"
        f"## Evaluation Metrics\n{metric_lines}\n\n"
        f"## Input Features ({len(features)})\n{feature_lines}\n\n"
        "## Ethical & Operational Guardrails\n"
        "- Predictions must be reviewed by a human analyst before account suspension.\n"
        "- Monitor PSI and KS drift weekly against training baselines.\n"
    )
    return {
        "model_name": model_name,
        "version": version,
        "generated_at_utc": generated_at,
        "metrics": metrics,
        "feature_count": len(features),
        "markdown": markdown,
    }
