"""Tests for dual-key secret rotation helper."""

from __future__ import annotations

from pathlib import Path
import sys

BACKEND_DIR = Path(__file__).resolve().parents[2]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.core.secret_rotation import (  # noqa: E402
    sign_with_active_secret,
    verify_with_rotated_secrets,
)


def test_secret_rotation_accepts_current_and_previous_key() -> None:
    msg = b"finsight-token-payload"
    old_sig = sign_with_active_secret("old_key_v1", msg)
    new_sig = sign_with_active_secret("new_key_v2", msg)

    active_ring = ["new_key_v2", "old_key_v1"]
    assert verify_with_rotated_secrets(active_ring, msg, new_sig) is True
    assert verify_with_rotated_secrets(active_ring, msg, old_sig) is True
    assert verify_with_rotated_secrets(["new_key_v2"], msg, old_sig) is False
