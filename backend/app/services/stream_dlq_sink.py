"""Streaming DLQ sink with retry-counter and max-attempts quarantine."""

from __future__ import annotations

from typing import Any


class StreamDLQSink:
    """Routes failed stream messages through bounded retries into quarantine."""

    def __init__(self, max_retries: int = 3) -> None:
        self.max_retries = max_retries
        self.retry_queue: list[dict[str, Any]] = []
        self.quarantine: list[dict[str, Any]] = []

    def record_failure(self, event_id: str, payload: dict[str, Any], error: str, attempt: int = 1) -> str:
        """Route failed event to retry_queue or quarantine if *attempt* >= *max_retries*."""
        entry = {"event_id": event_id, "payload": payload, "error": error, "attempt": attempt}
        if attempt >= self.max_retries:
            self.quarantine.append(entry)
            return "quarantined"
        self.retry_queue.append(entry)
        return "retry_scheduled"
