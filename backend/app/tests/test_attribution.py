"""Unit tests for local feature attribution module."""

from __future__ import annotations

from pathlib import Path
import sys

BACKEND_DIR = Path(__file__).resolve().parents[2]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.ml.attribution import compute_local_attributions  # noqa: E402


def test_compute_local_attributions_ranks_top_drivers() -> None:
    res = compute_local_attributions(
        feature_values={"amount_usd": 4500.0, "velocity_1h": 6.0, "country_risk": 0.1},
        baseline_means={"amount_usd": 200.0, "velocity_1h": 1.0, "country_risk": 0.2},
        weights={"amount_usd": 0.0005, "velocity_1h": 0.15, "country_risk": 0.5},
        top_k=2,
    )
    assert len(res["top_drivers"]) == 2
    assert res["top_drivers"][0]["feature"] == "amount_usd"
    assert res["total_attribution"] == round((4300.0 * 0.0005) + (5.0 * 0.15) + (-0.1 * 0.5), 6)
