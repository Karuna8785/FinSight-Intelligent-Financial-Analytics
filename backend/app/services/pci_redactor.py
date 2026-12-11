"""PCI-DSS PAN and CVV redaction utilities for logs and audit payloads."""

from __future__ import annotations

import re
from typing import Any

_PAN_RE = re.compile(r"\b(?:\d[ -]?){13,19}\b")
_SENSITIVE_KEYS = {"cvv", "cvc", "security_code", "pin", "track_data"}


def redact_pci_text(text: str) -> str:
    """Mask card PAN-like digit sequences, preserving only the last 4 digits."""

    def _mask(match: re.Match[str]) -> str:
        digits = re.sub(r"[ -]", "", match.group(0))
        if len(digits) < 13:
            return match.group(0)
        return "*" * (len(digits) - 4) + digits[-4:]

    return _PAN_RE.sub(_mask, text)


def redact_pci_payload(payload: dict[str, Any]) -> dict[str, Any]:
    """Recursively redact sensitive PCI fields and PANs from a dictionary."""
    cleaned: dict[str, Any] = {}
    for key, val in payload.items():
        if key.lower() in _SENSITIVE_KEYS:
            cleaned[key] = "***REDACTED***"
        elif isinstance(val, dict):
            cleaned[key] = redact_pci_payload(val)
        elif isinstance(val, str):
            cleaned[key] = redact_pci_text(val)
        else:
            cleaned[key] = val
    return cleaned
