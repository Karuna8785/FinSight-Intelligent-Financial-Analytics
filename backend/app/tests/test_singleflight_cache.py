"""Tests for single-flight cache stampede coalescer."""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import sys
import time

BACKEND_DIR = Path(__file__).resolve().parents[2]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.services.singleflight_cache import SingleFlightGroup  # noqa: E402


def test_singleflight_coalesces_concurrent_calls() -> None:
    sf = SingleFlightGroup()
    calls = {"count": 0}

    def slow_compute() -> int:
        calls["count"] += 1
        time.sleep(0.05)
        return 42

    with ThreadPoolExecutor(max_workers=4) as pool:
        results = list(pool.map(lambda _: sf.do("kpi_key", slow_compute), range(4)))

    assert results == [42, 42, 42, 42]
    assert calls["count"] == 1
