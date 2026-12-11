"""Tests for adversarial synthetic stress payload generator."""

from __future__ import annotations

from pathlib import Path
import sys

BACKEND_DIR = Path(__file__).resolve().parents[2]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.services.stress_generator import generate_adversarial_burst  # noqa: E402


def test_generate_adversarial_burst_determinism() -> None:
    b1 = generate_adversarial_burst(count=20, seed=5)
    b2 = generate_adversarial_burst(count=20, seed=5)
    assert len(b1) == 20
    assert b1 == b2
    assert b1[0]["transaction_ref"] == "STRESS-5-00000"
