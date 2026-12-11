"""Weighted anomaly ensemble combining Z-score, IQR outlier, and velocity signals."""

from __future__ import annotations

import numpy as np


def score_anomaly_ensemble(
    amounts: list[float],
    velocities: list[float],
    weights: tuple[float, float, float] = (0.4, 0.3, 0.3),
) -> list[dict[str, float | bool]]:
    """Compute normalized [0, 1] ensemble anomaly scores for a batch of transactions."""
    if len(amounts) != len(velocities) or not amounts:
        raise ValueError("amounts and velocities must be non-empty and of equal length")

    amt = np.asarray(amounts, dtype=float)
    vel = np.asarray(velocities, dtype=float)

    amt_std = float(np.std(amt)) or 1.0
    z_scores = np.clip(np.abs((amt - float(np.mean(amt))) / amt_std) / 4.0, 0.0, 1.0)

    q1, q3 = np.percentile(amt, [25, 75])
    iqr = float(q3 - q1) or 1.0
    iqr_scores = np.clip(np.maximum(0.0, amt - float(q3)) / (3.0 * iqr), 0.0, 1.0)

    vel_max = float(np.max(vel)) or 1.0
    vel_scores = np.clip(vel / vel_max, 0.0, 1.0)

    w_z, w_iqr, w_vel = weights
    combined = w_z * z_scores + w_iqr * iqr_scores + w_vel * vel_scores

    return [
        {
            "ensemble_score": round(float(score), 4),
            "is_anomaly": bool(score >= 0.6),
            "z_component": round(float(zc), 4),
            "iqr_component": round(float(ic), 4),
            "velocity_component": round(float(vc), 4),
        }
        for score, zc, ic, vc in zip(combined, z_scores, iqr_scores, vel_scores)
    ]
