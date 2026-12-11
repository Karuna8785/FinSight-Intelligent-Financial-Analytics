"""Cost-sensitive decision threshold optimizer for fraud detection models."""

from __future__ import annotations

from typing import Any


def find_optimal_fraud_threshold(
    y_true: list[int],
    y_prob: list[float],
    false_positive_cost: float = 15.0,
    false_negative_cost: float = 250.0,
    steps: int = 19,
) -> dict[str, Any]:
    """Sweep thresholds in (0.05..0.95) and return the one minimizing total expected cost."""
    if len(y_true) != len(y_prob) or not y_true:
        raise ValueError("y_true and y_prob must be non-empty and of equal length")

    best_threshold = 0.5
    best_cost = float("inf")
    best_fp = 0
    best_fn = 0

    for i in range(1, steps + 1):
        threshold = round(i / (steps + 1), 4)
        fp = sum(1 for yt, yp in zip(y_true, y_prob) if yt == 0 and yp >= threshold)
        fn = sum(1 for yt, yp in zip(y_true, y_prob) if yt == 1 and yp < threshold)
        total_cost = fp * false_positive_cost + fn * false_negative_cost
        if total_cost < best_cost:
            best_cost = total_cost
            best_threshold = threshold
            best_fp = fp
            best_fn = fn

    return {
        "optimal_threshold": best_threshold,
        "min_total_cost": round(best_cost, 2),
        "false_positives": best_fp,
        "false_negatives": best_fn,
    }
