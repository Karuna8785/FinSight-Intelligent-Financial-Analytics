"""Prometheus text-exposition format counter and gauge registry."""

from __future__ import annotations

from collections import defaultdict


class MetricsRegistry:
    """Lightweight Prometheus-compatible counter and gauge registry."""

    def __init__(self) -> None:
        self._counters: dict[str, float] = defaultdict(float)
        self._gauges: dict[str, float] = {}

    def inc_counter(self, name: str, value: float = 1.0) -> None:
        """Increment counter *name* by *value*."""
        self._counters[name] += value

    def set_gauge(self, name: str, value: float) -> None:
        """Set gauge *name* to *value*."""
        self._gauges[name] = value

    def render_prometheus_text(self) -> str:
        """Render all registered counters and gauges in Prometheus text format."""
        lines: list[str] = []
        for name, val in sorted(self._counters.items()):
            lines.append(f"# TYPE {name} counter")
            lines.append(f"{name} {val}")
        for name, val in sorted(self._gauges.items()):
            lines.append(f"# TYPE {name} gauge")
            lines.append(f"{name} {val}")
        return "\n".join(lines) + ("\n" if lines else "")
