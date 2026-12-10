"""Fine-grained permission matrix and FastAPI scope-enforcement dependencies."""

from __future__ import annotations

from collections.abc import Callable

from fastapi import Depends, HTTPException, Request, status

from app.core.deps import get_current_user
from app.models.user import User

PERMISSION_CATALOG: dict[str, str] = {
    "dashboard:read": "View executive financial KPIs and analytics.",
    "transactions:read": "Query transactions, FX breakdowns, and exports.",
    "transactions:write": "Create transactions and bulk CSV ingestion jobs.",
    "customers:read": "View customer profiles and 360 activity summaries.",
    "customers:write": "Create and update customer KYC/risk profiles.",
    "fraud:read": "Inspect ML model metrics and historical predictions.",
    "fraud:score": "Score transactions and run what-if fraud simulations.",
    "fraud:train": "Trigger ML model training and model promotion.",
    "reconciliation:run": "Execute payment reconciliation batches and add records.",
    "investigations:read": "View fraud investigation cases and analyst notes.",
    "investigations:write": "Create and update investigation cases and notes.",
    "alerts:manage": "Create and acknowledge/resolve real-time alerts.",
    "reports:generate": "Generate and export regulatory financial reports.",
    "audit:read": "Inspect immutable compliance audit logs.",
    "api_keys:manage": "Create and revoke institutional API keys.",
    "webhooks:manage": "Configure and test outbound transaction webhooks.",
    "rules:manage": "Configure and simulate fraud engine rules.",
}


def scope_matches(granted_scopes: list[str] | set[str], required_scope: str) -> bool:
    """Return True if granted_scopes covers required_scope via exact or wildcard match."""
    if "*" in granted_scopes:
        return True
    if required_scope in granted_scopes:
        return True
    if ":" in required_scope:
        domain = required_scope.split(":", 1)[0]
        if f"{domain}:*" in granted_scopes:
            return True
    return False


def effective_user_scopes(user: User, request: Request | None = None) -> set[str]:
    """Compute effective permission scopes, intersected with API key scopes if used."""
    role_scopes = set(user.role.permissions_json) if user.role else set()
    if request is not None and hasattr(request.state, "api_key_scopes"):
        key_scopes = set(request.state.api_key_scopes or [])
        if "*" in role_scopes:
            return key_scopes
        if "*" in key_scopes:
            return role_scopes
        return {s for s in key_scopes if scope_matches(role_scopes, s)}
    return role_scopes


def require_permissions(*required_scopes: str) -> Callable[[Request, User], User]:
    """Enforce fine-grained permission scopes on an endpoint."""

    def _checker(
        request: Request,
        current_user: User = Depends(get_current_user),
    ) -> User:
        granted = effective_user_scopes(current_user, request)
        missing = [scope for scope in required_scopes if not scope_matches(granted, scope)]
        if missing:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Missing required permission scope(s): {', '.join(missing)}.",
            )
        return current_user

    return _checker
