"""Tests for point-in-time feature store snapshotter."""

from __future__ import annotations

from pathlib import Path
import sys

import pytest

BACKEND_DIR = Path(__file__).resolve().parents[2]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.ml.feature_store import load_feature_lookup, save_feature_snapshot  # noqa: E402


def test_feature_snapshot_roundtrip_and_schema_validation(tmp_path: Path) -> None:
    snap_path = tmp_path / "features.json"
    summary = save_feature_snapshot(
        snap_path,
        entity_key="customer_id",
        required_features=["tx_count_1h", "spend_sum_24h"],
        rows=[
            {"customer_id": "C1", "tx_count_1h": 2, "spend_sum_24h": 450.0},
            {"customer_id": "C2", "tx_count_1h": 0, "spend_sum_24h": 0.0},
        ],
    )
    assert summary["row_count"] == 2
    lookup = load_feature_lookup(snap_path)
    assert lookup["C1"]["spend_sum_24h"] == 450.0

    with pytest.raises(ValueError, match="missing required features"):
        save_feature_snapshot(
            snap_path,
            entity_key="customer_id",
            required_features=["tx_count_1h", "spend_sum_24h"],
            rows=[{"customer_id": "C3", "tx_count_1h": 1}],
        )
