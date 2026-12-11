"""Verify Wave 4 expansion summary documentation exists and covers all waves."""

from __future__ import annotations

from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[3]


def test_wave4_expansion_summary_covers_all_waves() -> None:
    doc = REPO_ROOT / "docs" / "WAVE4_EXPANSION_SUMMARY.md"
    assert doc.is_file()
    text = doc.read_text(encoding="utf-8")
    for heading in ("Wave 1", "Wave 2", "Wave 3", "Wave 4"):
        assert heading in text
