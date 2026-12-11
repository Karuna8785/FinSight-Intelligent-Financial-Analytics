"""Tests for declarative data retention policy evaluator."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from pathlib import Path
import sys

import pytest

BACKEND_DIR = Path(__file__).resolve().parents[2]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.services.retention_policy_service import evaluate_retention_policy  # noqa: E402


def test_retention_policy_evaluates_expiry_and_compliance_hold() -> None:
    now = datetime(2026, 12, 11, tzinfo=timezone.utc)
    old_pred = now - timedelta(days=800)
    res_pred = evaluate_retention_policy("fraud_predictions", old_pred, now=now)
    assert res_pred["is_expired"] is True
    assert res_pred["eligible_for_execution"] is True
    assert res_pred["action"] == "purge"

    very_old_audit = now - timedelta(days=5000)
    res_audit = evaluate_retention_policy("audit_logs", very_old_audit, now=now)
    assert res_audit["is_expired"] is True
    assert res_audit["compliance_hold"] is True
    assert res_audit["eligible_for_execution"] is False

    with pytest.raises(ValueError, match="No retention rule"):
        evaluate_retention_policy("unknown_table", now, now=now)
