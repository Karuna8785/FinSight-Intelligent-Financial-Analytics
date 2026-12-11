"""Deep readiness probe aggregator for database and ML model artifact checks."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session


def run_readiness_checks(db: Session, model_artifact_path: Path | None = None) -> dict[str, Any]:
    """Verify database connectivity and optional ML artifact presence."""
    db_ok = False
    try:
        db.execute(text("SELECT 1"))
        db_ok = True
    except SQLAlchemyError:
        db_ok = False

    model_ok = True if model_artifact_path is None else model_artifact_path.is_file()
    ready = db_ok and model_ok
    return {
        "status": "ready" if ready else "degraded",
        "ready": ready,
        "checks": {
            "database": "ok" if db_ok else "error",
            "ml_artifact": "ok" if model_ok else "missing",
        },
    }
