"""Tests for HMAC-SHA256 webhook signing and replay protection."""

from __future__ import annotations

from pathlib import Path
import sys

BACKEND_DIR = Path(__file__).resolve().parents[2]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.core.webhook_signing import sign_webhook_payload, verify_webhook_signature  # noqa: E402


def test_webhook_signing_and_replay_window() -> None:
    payload = b'{"event":"alert.created","id":42}'
    ts, sig = sign_webhook_payload("whsec_test", payload, timestamp=1_700_000_000)
    assert verify_webhook_signature("whsec_test", payload, ts, sig, now_ts=1_700_000_050) is True
    assert verify_webhook_signature("whsec_test", payload, ts, "v1=bad", now_ts=1_700_000_050) is False
    assert verify_webhook_signature("whsec_test", payload, ts, sig, now_ts=1_700_001_000) is False
