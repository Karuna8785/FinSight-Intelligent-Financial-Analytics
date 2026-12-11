"""Tests for card network chargeback ratio monitor."""

from __future__ import annotations

from pathlib import Path
import sys

BACKEND_DIR = Path(__file__).resolve().parents[2]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.services.chargeback_monitor import evaluate_chargeback_ratio  # noqa: E402


def test_evaluate_chargeback_ratio_statuses() -> None:
    assert evaluate_chargeback_ratio(1000, 3)["status"] == "healthy"
    assert evaluate_chargeback_ratio(1000, 7)["status"] == "warning"
    assert evaluate_chargeback_ratio(1000, 12)["status"] == "breach"
