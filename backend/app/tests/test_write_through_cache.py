"""Tests for write-through cache wrapper."""

from __future__ import annotations

from pathlib import Path
import sys

BACKEND_DIR = Path(__file__).resolve().parents[2]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.services.write_through_cache import WriteThroughCache  # noqa: E402


def test_write_through_cache_syncs_backing_store() -> None:
    backing: dict[str, object] = {"existing": 10}
    cache = WriteThroughCache(backing)
    assert cache.get("existing") == 10
    cache.put("fresh", 99)
    assert backing["fresh"] == 99
    assert cache.get("fresh") == 99
