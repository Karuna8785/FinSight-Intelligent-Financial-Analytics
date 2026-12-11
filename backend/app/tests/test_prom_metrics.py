"""Tests for Prometheus text-exposition metrics registry."""

from __future__ import annotations

from pathlib import Path
import sys

BACKEND_DIR = Path(__file__).resolve().parents[2]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.core.prom_metrics import MetricsRegistry  # noqa: E402


def test_metrics_registry_renders_prometheus_text() -> None:
    reg = MetricsRegistry()
    reg.inc_counter("finsight_http_requests_total", 3)
    reg.set_gauge("finsight_active_investigations", 7)
    text = reg.render_prometheus_text()
    assert "# TYPE finsight_http_requests_total counter" in text
    assert "finsight_http_requests_total 3.0" in text
    assert "finsight_active_investigations 7" in text
