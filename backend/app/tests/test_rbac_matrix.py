"""Tests for RBAC least-privilege matrix validator."""

from __future__ import annotations

from pathlib import Path
import sys

BACKEND_DIR = Path(__file__).resolve().parents[2]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.core.rbac_matrix import audit_role_permissions  # noqa: E402


def test_audit_role_permissions_detects_excess_and_missing() -> None:
    clean = audit_role_permissions("viewer", {"analytics:read", "transactions:read"})
    assert clean["compliant"] is True

    over_privileged = audit_role_permissions(
        "viewer", {"analytics:read", "transactions:read", "compliance:export"}
    )
    assert over_privileged["compliant"] is False
    assert over_privileged["excess_permissions"] == ["compliance:export"]
