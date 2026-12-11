"""Tests for canonical request fingerprint generator."""

from __future__ import annotations

from pathlib import Path
import sys

BACKEND_DIR = Path(__file__).resolve().parents[2]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.core.request_fingerprint import compute_request_fingerprint  # noqa: E402


def test_request_fingerprint_is_key_order_invariant() -> None:
    fp1 = compute_request_fingerprint("post", "/api/v1/transactions", {"b": 2, "a": 1})
    fp2 = compute_request_fingerprint("POST", "/api/v1/transactions", {"a": 1, "b": 2})
    fp3 = compute_request_fingerprint("POST", "/api/v1/transactions", {"a": 1, "b": 3})
    assert fp1 == fp2
    assert fp1 != fp3
