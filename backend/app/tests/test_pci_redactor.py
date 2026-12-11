"""Tests for PCI-DSS PAN and CVV redaction utilities."""

from __future__ import annotations

from pathlib import Path
import sys

BACKEND_DIR = Path(__file__).resolve().parents[2]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.services.pci_redactor import redact_pci_payload, redact_pci_text  # noqa: E402


def test_redact_pci_text_and_payload() -> None:
    masked = redact_pci_text("Card 4111-1111-1111-4242 charged")
    assert "4111" not in masked
    assert masked.endswith("4242 charged")

    payload = redact_pci_payload({"card_note": "4111111111114242", "cvv": "999", "amount": 50})
    assert payload["cvv"] == "***REDACTED***"
    assert payload["card_note"] == "************4242"
    assert payload["amount"] == 50
