"""Two-sample Kolmogorov-Smirnov continuous feature drift detector."""

from __future__ import annotations

from typing import Any

from scipy.stats import ks_2samp


def detect_ks_feature_drift(
    baseline_samples: dict[str, list[float]],
    current_samples: dict[str, list[float]],
    alpha: float = 0.05,
) -> dict[str, Any]:
    """Run two-sample KS tests across shared numeric features."""
    results: dict[str, dict[str, float | bool]] = {}
    drifted_features: list[str] = []

    for feature in sorted(set(baseline_samples) & set(current_samples)):
        base = baseline_samples[feature]
        curr = current_samples[feature]
        if not base or not curr:
            continue
        stat, p_value = ks_2samp(base, curr)
        is_drifted = bool(p_value < alpha)
        if is_drifted:
            drifted_features.append(feature)
        results[feature] = {
            "ks_statistic": round(float(stat), 6),
            "p_value": round(float(p_value), 6),
            "drifted": is_drifted,
        }

    return {
        "alpha": alpha,
        "drifted_count": len(drifted_features),
        "drifted_features": drifted_features,
        "features": results,
    }
