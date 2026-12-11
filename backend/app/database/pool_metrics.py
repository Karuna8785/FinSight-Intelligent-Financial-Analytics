"""SQLAlchemy connection pool telemetry and health metrics collector."""

from __future__ import annotations

from typing import Any

from sqlalchemy.engine import Engine


def collect_pool_metrics(engine: Engine) -> dict[str, Any]:
    """Collect dialect and connection pool utilization metrics from *engine*."""
    pool = engine.pool
    pool_class = type(pool).__name__

    size = _safe_int_call(pool, "size")
    checked_in = _safe_int_call(pool, "checkedin")
    checked_out = _safe_int_call(pool, "checkedout")
    overflow = _safe_int_call(pool, "overflow")

    utilization_pct = 0.0
    if size is not None and size > 0 and checked_out is not None:
        utilization_pct = round((checked_out / size) * 100.0, 2)

    return {
        "dialect": engine.dialect.name,
        "pool_class": pool_class,
        "pool_size": size,
        "checked_in": checked_in,
        "checked_out": checked_out,
        "overflow": overflow,
        "utilization_pct": utilization_pct,
    }


def _safe_int_call(obj: Any, attr_name: str) -> int | None:
    attr = getattr(obj, attr_name, None)
    if callable(attr):
        try:
            return int(attr())
        except (TypeError, ValueError):
            return None
    return None
