"""Champion vs challenger shadow model evaluation and promotion gate."""

from __future__ import annotations

from typing import Any


def evaluate_shadow_challenger(
    champion_probs: list[float],
    challenger_probs: list[float],
    threshold: float = 0.5,
    min_agreement_rate: float = 0.85,
    max_mean_abs_delta: float = 0.15,
) -> dict[str, Any]:
    """Compare shadow challenger predictions against the production champion."""
    if len(champion_probs) != len(challenger_probs) or not champion_probs:
        raise ValueError("champion_probs and challenger_probs must be non-empty and equal length")

    agreements = sum(
        1
        for cp, sp in zip(champion_probs, challenger_probs)
        if (cp >= threshold) == (sp >= threshold)
    )
    agreement_rate = agreements / len(champion_probs)
    mean_abs_delta = sum(abs(cp - sp) for cp, sp in zip(champion_probs, challenger_probs)) / len(
        champion_probs
    )
    eligible = agreement_rate >= min_agreement_rate and mean_abs_delta <= max_mean_abs_delta
    return {
        "sample_count": len(champion_probs),
        "agreement_rate": round(agreement_rate, 4),
        "mean_abs_delta": round(mean_abs_delta, 4),
        "eligible_for_promotion": eligible,
    }
