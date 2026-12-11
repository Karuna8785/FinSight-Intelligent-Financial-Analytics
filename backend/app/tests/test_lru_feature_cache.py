"""Tests for bounded LRU ML feature cache."""

from __future__ import annotations

from pathlib import Path
import sys

BACKEND_DIR = Path(__file__).resolve().parents[2]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.ml.lru_feature_cache import LRUFeatureCache  # noqa: E402


def test_lru_feature_cache_eviction_order() -> None:
    cache = LRUFeatureCache(max_entries=2)
    cache.put("c1", {"v": 1})
    cache.put("c2", {"v": 2})
    assert cache.get("c1") == {"v": 1}  # c2 is now LRU
    cache.put("c3", {"v": 3})
    assert cache.get("c2") is None
    assert cache.get("c1") == {"v": 1}
    assert cache.get("c3") == {"v": 3}
