"""Tests for streaming transaction ingestion worker."""

from __future__ import annotations

from pathlib import Path
import sys

BACKEND_DIR = Path(__file__).resolve().parents[2]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.services.stream_ingestion_worker import StreamIngestionWorker  # noqa: E402


def test_stream_worker_commits_offsets_and_skips_duplicates() -> None:
    seen: list[str] = []

    def handle(payload: dict[str, object]) -> None:
        if payload.get("bad"):
            raise ValueError("malformed event")
        seen.append(str(payload["tx_ref"]))

    worker = StreamIngestionWorker(handle)
    res1 = worker.process_batch(
        0,
        [
            {"offset": 1, "payload": {"tx_ref": "TX-2"}},
            {"offset": 0, "payload": {"tx_ref": "TX-1"}},
            {"offset": 2, "payload": {"bad": True}},
        ],
    )
    assert res1 == {"partition": 0, "committed_offset": 2, "processed": 2, "failed": 1}
    assert seen == ["TX-1", "TX-2"]

    # Re-delivering offset <= 2 should be skipped idempotently
    res2 = worker.process_batch(0, [{"offset": 1, "payload": {"tx_ref": "TX-2"}}])
    assert res2["processed"] == 0
