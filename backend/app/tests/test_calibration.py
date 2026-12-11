"""Tests for Platt and isotonic probability calibration utilities."""

from __future__ import annotations

from pathlib import Path
import sys

import numpy as np

BACKEND_DIR = Path(__file__).resolve().parents[2]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.ml.calibration import (  # noqa: E402
    evaluate_calibration,
    fit_isotonic_calibrator,
    fit_platt_calibrator,
)


def test_platt_and_isotonic_calibration_improve_brier_score() -> None:
    raw = [0.40, 0.42, 0.44, 0.46, 0.48, 0.52, 0.54, 0.56, 0.58, 0.60] * 3
    y = [0, 0, 0, 0, 0, 1, 1, 1, 1, 1] * 3

    platt = fit_platt_calibrator(raw, y)
    platt_probs = platt.predict_proba(np.asarray(raw).reshape(-1, 1))[:, 1].tolist()
    platt_eval = evaluate_calibration(raw, platt_probs, y)
    assert platt_eval["calibrated_brier_score"] < platt_eval["raw_brier_score"]

    iso = fit_isotonic_calibrator(raw, y)
    iso_probs = iso.predict(np.asarray(raw)).tolist()
    iso_eval = evaluate_calibration(raw, iso_probs, y)
    assert iso_eval["calibrated_brier_score"] <= platt_eval["raw_brier_score"]
