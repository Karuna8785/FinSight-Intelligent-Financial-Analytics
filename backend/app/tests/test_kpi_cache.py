"""Tests for TTL KPI cache layer."""

from __future__ import annotations

from pathlib import Path
import sys

BACKEND_DIR = Path(__file__).resolve().parents[2]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.services.kpi_cache import KPICache  # noqa: E402


def test_kpi_cache_ttl_and_invalidation() -> None:
    cache = KPICache(default_ttl_seconds=30.0)
    assert cache.get("exec_kpis", now=0.0) is None
    cache.set("exec_kpis", {"volume": 1000}, now=0.0)
    assert cache.get("exec_kpis", now=10.0) == {"volume": 1000}
    assert cache.get("exec_kpis", now=35.0) is None
    cache.set("exec_kpis", {"volume": 2000}, now=40.0)
    cache.invalidate("exec_kpis")
    assert cache.get("exec_kpis", now=41.0) is None
    assert cache.stats()["hits"] == 1
