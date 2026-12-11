"""Tests for merchant concentration HHI risk calculator."""

from __future__ import annotations

from pathlib import Path
import sys

BACKEND_DIR = Path(__file__).resolve().parents[2]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.services.concentration_risk import compute_merchant_concentration  # noqa: E402


def test_compute_merchant_concentration_hhi_levels() -> None:
    concentrated = compute_merchant_concentration(
        [
            {"merchant_name": "MegaCorp", "amount_usd": 900.0},
            {"merchant_name": "SmallShop", "amount_usd": 100.0},
        ]
    )
    assert concentrated["hhi"] == 8200.0
    assert concentrated["concentration_level"] == "high"
    assert concentrated["top_merchants"][0]["merchant_name"] == "MegaCorp"
