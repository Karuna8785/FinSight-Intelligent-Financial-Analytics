"""Fuzzy sanctions and PEP watchlist screening helper."""

from __future__ import annotations

from difflib import SequenceMatcher
from typing import Any


def screen_entity_against_watchlist(
    entity_name: str,
    watchlist: list[str],
    min_similarity: float = 0.82,
) -> dict[str, Any]:
    """Screen *entity_name* against *watchlist* using normalized SequenceMatcher ratio."""
    target = " ".join(entity_name.strip().lower().split())
    matches: list[dict[str, Any]] = []
    for entry in watchlist:
        candidate = " ".join(entry.strip().lower().split())
        score = round(SequenceMatcher(None, target, candidate).ratio(), 4)
        if score >= min_similarity:
            matches.append({"watchlist_entry": entry, "similarity": score})

    matches.sort(key=lambda m: m["similarity"], reverse=True)
    return {
        "entity_name": entity_name,
        "flagged": bool(matches),
        "match_count": len(matches),
        "matches": matches,
    }
