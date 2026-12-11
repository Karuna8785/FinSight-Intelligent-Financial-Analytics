"""Role-permission matrix validator and least-privilege diff checker."""

from __future__ import annotations

from typing import Any

BASELINE_ROLE_PERMISSIONS: dict[str, set[str]] = {
    "viewer": {"analytics:read", "transactions:read"},
    "analyst": {"analytics:read", "transactions:read", "investigations:write", "alerts:write"},
    "compliance_officer": {
        "analytics:read",
        "transactions:read",
        "compliance:export",
        "audit:verify",
    },
    "admin": {"*"},
}


def audit_role_permissions(
    role_name: str,
    granted_permissions: set[str],
    baseline: dict[str, set[str]] | None = None,
) -> dict[str, Any]:
    """Compare *granted_permissions* against *baseline* least-privilege expectations."""
    ref = baseline or BASELINE_ROLE_PERMISSIONS
    expected = ref.get(role_name)
    if expected is None:
        raise ValueError(f"Unknown role: {role_name!r}")

    excess = sorted(granted_permissions - expected)
    missing = sorted(expected - granted_permissions)
    return {
        "role_name": role_name,
        "compliant": not excess and not missing,
        "excess_permissions": excess,
        "missing_permissions": missing,
    }
