"""JSONL dead-letter queue (DLQ) for failed ETL gateway payloads."""

from __future__ import annotations

from datetime import datetime, timezone
import json
from pathlib import Path
from typing import Any

from app.services.etl_gateway_normalizer import normalize_gateway_record


def enqueue_dlq_records(
    dlq_path: Path,
    gateway: str,
    rejected_items: list[dict[str, Any]],
) -> int:
    """Append rejected ETL items to *dlq_path* as JSONL entries."""
    if not rejected_items:
        return 0
    dlq_path.parent.mkdir(parents=True, exist_ok=True)
    now_iso = datetime.now(timezone.utc).isoformat()
    with dlq_path.open("a", encoding="utf-8") as fh:
        for item in rejected_items:
            entry = {
                "gateway": gateway,
                "error": item.get("error", "unknown"),
                "raw": item.get("raw", {}),
                "enqueued_at_utc": now_iso,
            }
            fh.write(json.dumps(entry) + "\n")
    return len(rejected_items)


def replay_dlq_records(dlq_path: Path) -> dict[str, Any]:
    """Attempt to re-normalize queued DLQ entries, rewriting remaining failures."""
    if not dlq_path.exists():
        return {"replayed_count": 0, "remaining_count": 0, "normalized": []}

    lines = [ln for ln in dlq_path.read_text(encoding="utf-8").splitlines() if ln.strip()]
    normalized: list[dict[str, Any]] = []
    still_failing: list[str] = []

    for line in lines:
        entry = json.loads(line)
        try:
            rec = normalize_gateway_record(entry["gateway"], entry["raw"])
            normalized.append(rec.to_dict())
        except (KeyError, TypeError, ValueError):
            still_failing.append(line)

    dlq_path.write_text(
        ("\n".join(still_failing) + "\n") if still_failing else "",
        encoding="utf-8",
    )
    return {
        "replayed_count": len(normalized),
        "remaining_count": len(still_failing),
        "normalized": normalized,
    }
