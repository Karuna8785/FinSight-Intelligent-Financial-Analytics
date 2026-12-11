"""Unit tests for weighted anomaly ensemble scorer."""

from __future__ import annotations

from pathlib import Path
import sys

BACKEND_DIR = Path(__file__).resolve().parents[2]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.ml.anomaly_ensemble import score_anomaly_ensemble  # noqa: E402


def test_score_anomaly_ensemble_flags_extreme_outlier() -> None:
    amounts = [50.0, 55.0, 48.0, 52.0, 60.0, 51.0, 49.0, 5000.0]
    velocities = [1.0, 1.0, 2.0, 1.0, 1.0, 2.0, 1.0, 15.0]
    results = score_anomaly_ensemble(amounts, velocities)
    assert len(results) == len(amounts)
    assert results[-1]["is_anomaly"] is True
    assert results[0]["is_anomaly"] is False
