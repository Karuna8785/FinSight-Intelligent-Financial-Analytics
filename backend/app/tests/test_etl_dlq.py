"""Tests for ETL dead-letter queue enqueue and replay."""

from __future__ import annotations

import json
from pathlib import Path
import sys

BACKEND_DIR = Path(__file__).resolve().parents[2]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.services.etl_dlq_service import enqueue_dlq_records, replay_dlq_records  # noqa: E402


def test_dlq_enqueue_and_partial_replay(tmp_path: Path) -> None:
    dlq_path = tmp_path / "dlq.jsonl"
    count = enqueue_dlq_records(
        dlq_path,
        "stripe",
        [
            {
                "error": "bad currency",
                "raw": {
                    "id": "ch_fix",
                    "amount": 1500,
                    "currency": "USD",
                    "status": "succeeded",
                    "created": 1765411200,
                    "metadata": {"transaction_ref": "TX-FIX"},
                },
            },
            {"error": "missing fields", "raw": {"id": "ch_broken"}},
        ],
    )
    assert count == 2

    res = replay_dlq_records(dlq_path)
    assert res["replayed_count"] == 1
    assert res["remaining_count"] == 1
    remaining_lines = [ln for ln in dlq_path.read_text(encoding="utf-8").splitlines() if ln.strip()]
    assert len(remaining_lines) == 1
    assert json.loads(remaining_lines[0])["raw"]["id"] == "ch_broken"
