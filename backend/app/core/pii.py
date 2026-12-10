"""PII masking, redaction, and deterministic pseudonymization helpers."""

from __future__ import annotations

import hashlib
import hmac
from typing import Any


def mask_email(email: str) -> str:
    """Mask local-part characters of an email while preserving domain visibility."""
    cleaned = (email or "").strip()
    if "@" not in cleaned:
        return "***"
    local, domain = cleaned.split("@", 1)
    if len(local) <= 2:
        masked_local = "*" * len(local)
    else:
        masked_local = f"{local[0]}{'*' * (len(local) - 2)}{local[-1]}"
    return f"{masked_local}@{domain}"


def mask_phone(phone: str) -> str:
    """Mask all but the last four digits of a phone number."""
    digits = [ch for ch in (phone or "") if ch.isdigit()]
    if not digits:
        return ""
    if len(digits) <= 4:
        return "*" * len(digits)
    return f"{'*' * (len(digits) - 4)}{''.join(digits[-4:])}"


def mask_identifier(value: str, visible_tail: int = 4) -> str:
    """Mask an arbitrary identifier leaving only the trailing characters visible."""
    cleaned = (value or "").strip()
    if len(cleaned) <= visible_tail:
        return "*" * len(cleaned)
    return f"{'*' * (len(cleaned) - visible_tail)}{cleaned[-visible_tail:]}"


def pseudonymize_identifier(value: str, salt: str) -> str:
    """Compute a stable HMAC-SHA256 pseudonym token for analytics exports."""
    digest = hmac.new(
        salt.encode("utf-8"),
        (value or "").strip().lower().encode("utf-8"),
        hashlib.sha256,
    ).hexdigest()
    return f"psn_{digest[:20]}"


def redact_customer_dict(customer: dict[str, Any], *, salt: str = "finsight-pii") -> dict[str, Any]:
    """Return a copy of a customer dictionary with masked email/phone and pseudonym."""
    redacted = dict(customer)
    if "email" in redacted and redacted["email"]:
        redacted["email_pseudonym"] = pseudonymize_identifier(str(redacted["email"]), salt)
        redacted["email"] = mask_email(str(redacted["email"]))
    if "phone" in redacted and redacted["phone"]:
        redacted["phone"] = mask_phone(str(redacted["phone"]))
    if "full_name" in redacted and redacted["full_name"]:
        parts = str(redacted["full_name"]).split()
        redacted["full_name"] = " ".join(
            f"{p[0]}{'*' * max(1, len(p) - 1)}" for p in parts if p
        )
    return redacted
