"""Probability calibration helpers (Platt & Isotonic) and Brier score evaluation."""

from __future__ import annotations

import numpy as np
from sklearn.isotonic import IsotonicRegression
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import brier_score_loss


def fit_platt_calibrator(raw_probs: list[float], y_true: list[int]) -> LogisticRegression:
    """Fit a logistic Platt scaling calibrator on raw model probabilities."""
    probs = np.asarray(raw_probs, dtype=float).reshape(-1, 1)
    targets = np.asarray(y_true, dtype=int)
    model = LogisticRegression(C=100.0, solver="lbfgs")
    model.fit(probs, targets)
    return model


def fit_isotonic_calibrator(raw_probs: list[float], y_true: list[int]) -> IsotonicRegression:
    """Fit a monotonic isotonic regression calibrator on raw model probabilities."""
    probs = np.asarray(raw_probs, dtype=float)
    targets = np.asarray(y_true, dtype=float)
    iso = IsotonicRegression(y_min=0.0, y_max=1.0, out_of_bounds="clip")
    iso.fit(probs, targets)
    return iso


def evaluate_calibration(
    raw_probs: list[float],
    calibrated_probs: list[float],
    y_true: list[int],
) -> dict[str, float]:
    """Compare Brier score before and after probability calibration."""
    y_arr = np.asarray(y_true, dtype=int)
    raw_brier = float(brier_score_loss(y_arr, np.asarray(raw_probs, dtype=float)))
    cal_brier = float(brier_score_loss(y_arr, np.asarray(calibrated_probs, dtype=float)))
    return {
        "raw_brier_score": round(raw_brier, 6),
        "calibrated_brier_score": round(cal_brier, 6),
        "brier_improvement": round(raw_brier - cal_brier, 6),
    }
