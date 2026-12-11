"""Streaming transaction ingestion worker with offset tracking and DLQ routing."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any


class StreamIngestionWorker:
    """Processes partitioned stream batches with idempotent offset tracking."""

    def __init__(self, handler: Callable[[dict[str, Any]], None]) -> None:
        self.handler = handler
        self.committed_offsets: dict[int, int] = {}
        self.processed_count = 0
        self.failed_events: list[dict[str, Any]] = []

    def process_batch(self, partition: int, messages: list[dict[str, Any]]) -> dict[str, Any]:
        """Process ordered messages in *partition*, skipping already-committed offsets."""
        last_offset = self.committed_offsets.get(partition, -1)
        batch_ok = 0
        batch_err = 0

        for msg in sorted(messages, key=lambda m: int(m["offset"])):
            offset = int(msg["offset"])
            if offset <= last_offset:
                continue
            try:
                self.handler(msg["payload"])
                self.processed_count += 1
                batch_ok += 1
                last_offset = offset
            except Exception as exc:
                batch_err += 1
                self.failed_events.append(
                    {"partition": partition, "offset": offset, "error": str(exc)}
                )
                last_offset = offset

        self.committed_offsets[partition] = last_offset
        return {
            "partition": partition,
            "committed_offset": last_offset,
            "processed": batch_ok,
            "failed": batch_err,
        }
