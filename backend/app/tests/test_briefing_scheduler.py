"""Tests for executive scheduled briefing builder."""

from __future__ import annotations

from pathlib import Path
import sys

BACKEND_DIR = Path(__file__).resolve().parents[2]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.services.briefing_scheduler import build_executive_briefing  # noqa: E402


def test_build_executive_briefing_renders_posture_and_metrics() -> None:
    brief = build_executive_briefing("2026-W50", 1_250_000.0, 2.45, 12, 18_400.0)
    assert brief["risk_posture"] == "elevated"
    assert "$1,250,000.00" in brief["markdown"]
    assert "ELEVATED" in brief["markdown"]
