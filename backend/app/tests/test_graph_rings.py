"""Unit tests for fraud ring bipartite graph indicator detector."""

from __future__ import annotations

from pathlib import Path
import sys

BACKEND_DIR = Path(__file__).resolve().parents[2]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.ml.graph_rings import detect_fraud_ring_clusters  # noqa: E402


def test_detect_fraud_ring_clusters_identifies_shared_device_and_ip() -> None:
    events = [
        {"customer_id": "C1", "device_id": "DEV-99", "ip_address": "10.0.0.1", "amount_usd": 500},
        {"customer_id": "C2", "device_id": "DEV-99", "ip_address": "10.0.0.2", "amount_usd": 700},
        {"customer_id": "C3", "device_id": "DEV-99", "ip_address": "10.0.0.3", "amount_usd": 800},
        {"customer_id": "C4", "device_id": "DEV-01", "ip_address": "10.0.0.4", "amount_usd": 100},
    ]
    clusters = detect_fraud_ring_clusters(events, min_shared_customers=3)
    assert len(clusters) == 1
    assert clusters[0]["entity_type"] == "device_id"
    assert clusters[0]["entity_value"] == "DEV-99"
    assert clusters[0]["shared_customer_count"] == 3
    assert clusters[0]["total_volume_usd"] == 2000.0
