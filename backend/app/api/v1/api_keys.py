"""Institutional API key management and permission matrix router."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Request, status
from sqlalchemy.orm import Session

from app.core.deps import get_client_ip, get_current_user, require_roles
from app.core.permissions import PERMISSION_CATALOG, effective_user_scopes, require_permissions
from app.database.session import get_db
from app.models.user import User
from app.schemas.api_key import ApiKeyCreate, ApiKeyCreatedOut, ApiKeyOut
from app.services.api_key_service import create_api_key, list_api_keys, revoke_api_key

router = APIRouter(prefix="/api-keys", tags=["API Keys & Permissions"])


@router.get("/permissions/catalog")
def permission_catalog(
    request: Request,
    current_user: User = Depends(get_current_user),
) -> dict:
    """Return the FinSight permission catalog and the caller's effective scopes."""
    return {
        "catalog": PERMISSION_CATALOG,
        "effective_scopes": sorted(effective_user_scopes(current_user, request)),
    }


@router.get("", response_model=list[ApiKeyOut])
def get_api_keys(
    actor: User = Depends(require_roles("admin", "analyst")),
    db: Session = Depends(get_db),
) -> list[ApiKeyOut]:
    """List institutional API keys owned by the caller (or all keys for admins)."""
    return [ApiKeyOut.model_validate(row) for row in list_api_keys(db, actor=actor)]


@router.post("", response_model=ApiKeyCreatedOut, status_code=status.HTTP_201_CREATED)
def issue_api_key(
    payload: ApiKeyCreate,
    request: Request,
    actor: User = Depends(require_permissions("api_keys:manage")),
    db: Session = Depends(get_db),
) -> ApiKeyCreatedOut:
    """Create a scoped institutional API key and return the plaintext secret once."""
    row, raw_secret = create_api_key(
        db,
        payload=payload,
        actor=actor,
        ip_address=get_client_ip(request),
    )
    base = ApiKeyOut.model_validate(row).model_dump()
    return ApiKeyCreatedOut(**base, raw_api_key=raw_secret)


@router.delete("/{key_id}", response_model=ApiKeyOut)
def delete_api_key(
    key_id: int,
    request: Request,
    actor: User = Depends(require_permissions("api_keys:manage")),
    db: Session = Depends(get_db),
) -> ApiKeyOut:
    """Revoke an institutional API key."""
    row = revoke_api_key(
        db,
        key_id=key_id,
        actor=actor,
        ip_address=get_client_ip(request),
    )
    return ApiKeyOut.model_validate(row)
