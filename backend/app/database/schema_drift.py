"""Schema drift detector comparing SQLAlchemy ORM metadata against live DB."""

from __future__ import annotations

from typing import Any

from sqlalchemy import inspect
from sqlalchemy.engine import Engine

from app.database.base import Base
import app.models  # noqa: F401


def detect_schema_drift(engine: Engine) -> dict[str, Any]:
    """Compare ORM *Base.metadata* tables and columns against *engine*."""
    inspector = inspect(engine)
    live_tables = set(inspector.get_table_names())
    expected_tables = set(Base.metadata.tables.keys())

    missing_tables = sorted(expected_tables - live_tables)
    extra_tables = sorted(t for t in (live_tables - expected_tables) if t != "alembic_version")

    missing_columns: dict[str, list[str]] = {}
    extra_columns: dict[str, list[str]] = {}

    for table_name in sorted(expected_tables & live_tables):
        expected_cols = {col.name for col in Base.metadata.tables[table_name].columns}
        live_cols = {col["name"] for col in inspector.get_columns(table_name)}
        if expected_cols - live_cols:
            missing_columns[table_name] = sorted(expected_cols - live_cols)
        if live_cols - expected_cols:
            extra_columns[table_name] = sorted(live_cols - expected_cols)

    has_drift = bool(missing_tables or extra_tables or missing_columns or extra_columns)
    return {
        "has_drift": has_drift,
        "missing_tables": missing_tables,
        "extra_tables": extra_tables,
        "missing_columns": missing_columns,
        "extra_columns": extra_columns,
    }
