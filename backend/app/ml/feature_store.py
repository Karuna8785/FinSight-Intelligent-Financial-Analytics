"""Point-in-time feature store snapshotter with schema validation."""

from __future__ import annotations

from datetime import datetime, timezone
import json
from pathlib import Path
from typing import Any


def save_feature_snapshot(
    snapshot_path: Path,
    entity_key: str,
    required_features: list[str],
    rows: list[dict[str, Any]],
) -> dict[str, Any]:
    """Validate *rows* against *required_features* and persist a point-in-time JSON snapshot."""
    for idx, row in enumerate(rows):
        if entity_key not in row:
            raise ValueError(f"Row {idx} missing entity key {entity_key!r}")
        missing = [feat for feat in required_features if feat not in row]
        if missing:
            raise ValueError(f"Row {idx} missing required features: {missing}")

    payload = {
        "entity_key": entity_key,
        "required_features": required_features,
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
        "row_count": len(rows),
        "rows": rows,
    }
    snapshot_path.parent.mkdir(parents=True, exist_ok=True)
    snapshot_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    return {"row_count": len(rows), "snapshot_path": str(snapshot_path)}


def load_feature_lookup(snapshot_path: Path) -> dict[str, dict[str, Any]]:
    """Load a persisted feature snapshot keyed by its entity_key."""
    payload = json.loads(snapshot_path.read_text(encoding="utf-8"))
    entity_key = payload["entity_key"]
    return {str(row[entity_key]): row for row in payload.get("rows", [])}
