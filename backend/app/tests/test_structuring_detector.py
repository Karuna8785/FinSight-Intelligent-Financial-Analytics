"""Tests for AML structuring threshold-splitting detector."""

from __future__ import annotations

from pathlib import Path
import sys

BACKEND_DIR = Path(__file__).resolve().parents[2]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.services.structuring_detector import detect_structuring_patterns  # noqa: E402


def test_detect_structuring_patterns_flags_split_transactions() -> None:
    txs = [
        {"customer_id": "C-SMURF", "amount_usd": 9500.0},
        {"customer_id": "C-SMURF", "amount_usd": 9200.0},
        {"customer_id": "C-NORMAL", "amount_usd": 120.0},
    ]
    findings = detect_structuring_patterns(txs)
    assert len(findings) == 1
    assert findings[0]["customer_id"] == "C-SMURF"
    assert findings[0]["aggregate_usd"] == 18700.0
