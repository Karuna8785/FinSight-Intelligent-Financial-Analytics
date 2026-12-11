"""Tests for fuzzy sanctions and PEP watchlist screener."""

from __future__ import annotations

from pathlib import Path
import sys

BACKEND_DIR = Path(__file__).resolve().parents[2]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.services.sanctions_screener import screen_entity_against_watchlist  # noqa: E402


def test_screen_entity_against_watchlist_flags_fuzzy_match() -> None:
    watchlist = ["Viktor Petrovich", "Global Shell Holdings"]
    hit = screen_entity_against_watchlist("Victor Petrovich", watchlist)
    assert hit["flagged"] is True
    assert hit["matches"][0]["watchlist_entry"] == "Viktor Petrovich"

    clean = screen_entity_against_watchlist("Acme Retail Corp", watchlist)
    assert clean["flagged"] is False
