"""Local feature attribution (Shapley-style linear surrogate) for fraud predictions."""

from __future__ import annotations

from typing import Any


def compute_local_attributions(
    feature_values: dict[str, float],
    baseline_means: dict[str, float],
    weights: dict[str, float],
    top_k: int = 5,
) -> dict[str, Any]:
    """Compute additive feature contributions relative to *baseline_means*."""
    contributions: list[dict[str, float | str]] = []
    for name, val in feature_values.items():
        base = float(baseline_means.get(name, 0.0))
        w = float(weights.get(name, 0.0))
        delta = val - base
        contrib = round(delta * w, 6)
        contributions.append(
            {
                "feature": name,
                "value": float(val),
                "baseline": base,
                "contribution": contrib,
            }
        )

    ranked = sorted(contributions, key=lambda c: abs(float(c["contribution"])), reverse=True)
    return {
        "total_attribution": round(sum(float(c["contribution"]) for c in contributions), 6),
        "top_drivers": ranked[:top_k],
    }
