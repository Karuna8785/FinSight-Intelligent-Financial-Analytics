"""Tests for seasonal decomposition cashflow forecaster."""

from __future__ import annotations

from pathlib import Path
import sys

import pytest

BACKEND_DIR = Path(__file__).resolve().parents[2]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.services.seasonal_forecast import forecast_seasonal_cashflow  # noqa: E402


def test_seasonal_forecast_captures_weekly_pattern_and_bounds() -> None:
    series = [
        100 + 2 * i + (25 if i % 7 in {4, 5} else -10)
        for i in range(21)
    ]
    res = forecast_seasonal_cashflow(series, horizon=7, season_length=7)
    assert res["slope"] > 0
    assert len(res["forecast"]) == 7  # type: ignore[arg-type]
    first = res["forecast"][0]  # type: ignore[index]
    assert first["lower_95"] <= first["predicted"] <= first["upper_95"]

    with pytest.raises(ValueError, match="at least"):
        forecast_seasonal_cashflow([1.0, 2.0], horizon=3, season_length=7)
