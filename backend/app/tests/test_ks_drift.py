"""Tests for two-sample Kolmogorov-Smirnov feature drift detector."""

from __future__ import annotations

from pathlib import Path
import sys

BACKEND_DIR = Path(__file__).resolve().parents[2]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.ml.ks_drift import detect_ks_feature_drift  # noqa: E402


def test_detect_ks_feature_drift_flags_shifted_distribution() -> None:
    baseline = {
        "amount_usd": [10.0, 20.0, 30.0, 40.0, 50.0] * 10,
        "velocity_1h": [1.0, 2.0, 1.0, 2.0, 1.0] * 10,
    }
    current = {
        "amount_usd": [500.0, 600.0, 700.0, 800.0, 900.0] * 10,
        "velocity_1h": [1.0, 2.0, 1.0, 2.0, 1.0] * 10,
    }
    report = detect_ks_feature_drift(baseline, current, alpha=0.05)
    assert report["drifted_features"] == ["amount_usd"]
    assert report["features"]["amount_usd"]["drifted"] is True
    assert report["features"]["velocity_1h"]["drifted"] is False
