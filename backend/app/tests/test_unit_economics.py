"""Tests for payment unit economics calculator."""

from __future__ import annotations

from pathlib import Path
import sys

BACKEND_DIR = Path(__file__).resolve().parents[2]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.services.unit_economics import compute_unit_economics  # noqa: E402


def test_compute_unit_economics_metrics() -> None:
    res = compute_unit_economics(
        gross_volume_usd=100_000.0,
        fee_revenue_usd=2_900.0,
        interchange_cost_usd=1_800.0,
        fraud_loss_usd=230.0,
    )
    assert res["gross_take_rate_bps"] == 290.0
    assert res["net_contribution_usd"] == 870.0
    assert res["net_margin_pct"] == 30.0
