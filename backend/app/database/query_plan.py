"""SQLAlchemy query execution plan analyzer for index usage verification."""

from __future__ import annotations

from typing import Any

from sqlalchemy import text
from sqlalchemy.orm import Session
from sqlalchemy.sql import Executable


def explain_query_plan(db: Session, statement: Executable) -> dict[str, Any]:
    """Run dialect-appropriate EXPLAIN on *statement* and summarize index usage."""
    bind = db.get_bind()
    dialect_name = bind.dialect.name
    compiled = statement.compile(dialect=bind.dialect, compile_kwargs={"literal_binds": True})
    sql_text = str(compiled)

    if dialect_name == "sqlite":
        rows = db.execute(text(f"EXPLAIN QUERY PLAN {sql_text}")).all()
        steps = [str(row[-1]) for row in rows]
        uses_index = any("USING INDEX" in step or "USING COVERING INDEX" in step for step in steps)
        full_scan = any("SCAN " in step and "USING " not in step for step in steps)
        return {
            "dialect": dialect_name,
            "uses_index": uses_index,
            "full_table_scan": full_scan,
            "plan_steps": steps,
        }

    if dialect_name == "postgresql":
        rows = db.execute(text(f"EXPLAIN (FORMAT TEXT) {sql_text}")).all()
        steps = [str(row[0]) for row in rows]
        uses_index = any("Index Scan" in step or "Index Only Scan" in step for step in steps)
        full_scan = any("Seq Scan" in step for step in steps)
        return {
            "dialect": dialect_name,
            "uses_index": uses_index,
            "full_table_scan": full_scan,
            "plan_steps": steps,
        }

    raise ValueError(f"Unsupported dialect for query plan analysis: {dialect_name!r}")
