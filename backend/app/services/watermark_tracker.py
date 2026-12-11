"""Event-time watermark tracker and late-arrival detector for streaming pipelines."""

from __future__ import annotations


class WatermarkTracker:
    """Tracks max observed event time minus allowed lateness slack."""

    def __init__(self, allowed_lateness_seconds: int = 30) -> None:
        self.allowed_lateness_seconds = allowed_lateness_seconds
        self.max_event_epoch: int | None = None
        self.late_count = 0

    @property
    def watermark_epoch(self) -> int:
        """Current watermark timestamp in epoch seconds."""
        if self.max_event_epoch is None:
            return 0
        return max(0, self.max_event_epoch - self.allowed_lateness_seconds)

    def observe(self, event_epoch: int) -> bool:
        """Observe *event_epoch*; return True if on-time, False if late."""
        if self.max_event_epoch is None or event_epoch > self.max_event_epoch:
            self.max_event_epoch = event_epoch
            return True
        if event_epoch < self.watermark_epoch:
            self.late_count += 1
            return False
        return True
