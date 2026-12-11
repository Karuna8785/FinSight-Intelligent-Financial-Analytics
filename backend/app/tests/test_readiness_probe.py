"""Tests for deep readiness probe aggregator."""

from __future__ import annotations

from pathlib import Path
import sys

from sqlalchemy.orm import Session

BACKEND_DIR = Path(__file__).resolve().parents[2]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.core.readiness_probe import run_readiness_checks  # noqa: E402


def test_readiness_checks_db_and_missing_artifact(db_session: Session, tmp_path: Path) -> None:
    ok = run_readiness_checks(db_session)
    assert ok["ready"] is True
    assert ok["checks"]["database"] == "ok"

    degraded = run_readiness_checks(db_session, model_artifact_path=tmp_path / "missing.joblib")
    assert degraded["ready"] is False
    assert degraded["status"] == "degraded"
    assert degraded["checks"]["ml_artifact"] == "missing"
