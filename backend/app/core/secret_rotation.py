"""Dual-key secret rotation helper for zero-downtime JWT and HMAC rollover."""

from __future__ import annotations

import hashlib
import hmac


def sign_with_active_secret(active_secret: str, message: bytes) -> str:
    """Sign *message* using the current active secret."""
    return hmac.new(active_secret.encode("utf-8"), message, hashlib.sha256).hexdigest()


def verify_with_rotated_secrets(
    secrets: list[str],
    message: bytes,
    signature: str,
) -> bool:
    """Verify *signature* against an ordered list of active/previous secrets."""
    for secret in secrets:
        if not secret:
            continue
        expected = sign_with_active_secret(secret, message)
        if hmac.compare_digest(expected, signature):
            return True
    return False
