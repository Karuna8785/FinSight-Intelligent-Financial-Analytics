"""Tests for multi-currency FX exposure report."""

from __future__ import annotations

from pathlib import Path
import sys

BACKEND_DIR = Path(__file__).resolve().parents[2]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.services.fx_exposure import compute_fx_exposure  # noqa: E402


def test_compute_fx_exposure_and_shock_impact() -> None:
    res = compute_fx_exposure(
        [
            {"currency": "USD", "amount_usd": 5000.0},
            {"currency": "EUR", "amount_usd": 2000.0},
            {"currency": "GBP", "amount_usd": 1000.0},
        ],
        shock_pct=5.0,
    )
    assert res["total_non_usd_exposure_usd"] == 3000.0
    assert res["estimated_shock_impact_usd"] == 150.0
