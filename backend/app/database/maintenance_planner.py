"""Database maintenance SQL planner (VACUUM/ANALYZE/REINDEX) by table volume."""

from __future__ import annotations

import re

_IDENTIFIER_RE = re.compile(r"^[a-z_][a-z0-9_]*$")


def build_maintenance_plan(
    dialect: str,
    table_row_counts: dict[str, int],
    analyze_threshold: int = 100,
    vacuum_threshold: int = 1000,
) -> list[str]:
    """Generate dialect-appropriate maintenance SQL statements for tables exceeding thresholds."""
    norm_dialect = dialect.strip().lower()
    if norm_dialect not in {"postgresql", "sqlite"}:
        raise ValueError(f"Unsupported dialect: {dialect!r}")

    statements: list[str] = []
    for table_name, row_count in sorted(table_row_counts.items()):
        if not _IDENTIFIER_RE.match(table_name):
            raise ValueError(f"Invalid table identifier: {table_name!r}")
        if norm_dialect == "postgresql":
            if row_count >= vacuum_threshold:
                statements.append(f"VACUUM (ANALYZE) {table_name};")
            elif row_count >= analyze_threshold:
                statements.append(f"ANALYZE {table_name};")
        else:
            if row_count >= analyze_threshold:
                statements.append(f"ANALYZE {table_name};")

    if norm_dialect == "sqlite" and any(v >= vacuum_threshold for v in table_row_counts.values()):
        statements.append("VACUUM;")
    return statements
