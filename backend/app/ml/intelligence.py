"""Advanced ML intelligence modules: PSI drift, cost-sensitive threshold tuning,
Isolation Forest anomaly detection, and K-Means customer segmentation.
"""

from __future__ import annotations

from typing import Any

import numpy as np
from sklearn.cluster import KMeans
from sklearn.ensemble import IsolationForest
from sklearn.preprocessing import StandardScaler


def compute_psi(expected: list[float], actual: list[float], buckets: int = 10) -> dict[str, Any]:
    """Compute Population Stability Index (PSI) between baseline and recent feature distributions."""
    if len(expected) < 5 or len(actual) < 5:
        return {
            "psi": 0.0,
            "status": "insufficient_data",
            "expected_count": len(expected),
            "actual_count": len(actual),
        }

    exp_arr = np.asarray(expected, dtype=float)
    act_arr = np.asarray(actual, dtype=float)
    effective_buckets = min(buckets, max(2, min(len(expected), len(actual)) // 5))
    quantiles = np.linspace(0.0, 1.0, effective_buckets + 1)
    edges = np.quantile(exp_arr, quantiles)
    edges[0] = -np.inf
    edges[-1] = np.inf
    edges = np.unique(edges)
    if len(edges) < 3:
        return {
            "psi": 0.0,
            "status": "stable",
            "expected_count": len(expected),
            "actual_count": len(actual),
        }

    exp_counts, _ = np.histogram(exp_arr, bins=edges)
    act_counts, _ = np.histogram(act_arr, bins=edges)

    # Laplace smoothing prevents zero-count bin spikes on small sample windows
    alpha = 0.5
    n_bins = len(exp_counts)
    exp_pct = (exp_counts + alpha) / (exp_counts.sum() + alpha * n_bins)
    act_pct = (act_counts + alpha) / (act_counts.sum() + alpha * n_bins)
    psi_val = float(np.sum((act_pct - exp_pct) * np.log(act_pct / exp_pct)))
    psi_rounded = round(psi_val, 4)

    if psi_rounded >= 0.25:
        status = "significant_drift"
    elif psi_rounded >= 0.10:
        status = "moderate_drift"
    else:
        status = "stable"

    return {
        "psi": psi_rounded,
        "status": status,
        "expected_count": len(expected),
        "actual_count": len(actual),
    }


def optimize_cost_threshold(
    y_true: list[int],
    probabilities: list[float],
    *,
    false_positive_cost: float = 15.0,
    false_negative_cost: float = 450.0,
) -> dict[str, Any]:
    """Find classification threshold minimizing expected fraud + manual review cost."""
    y = np.asarray(y_true, dtype=int)
    p = np.asarray(probabilities, dtype=float)
    if len(y) == 0 or len(y) != len(p):
        return {
            "optimal_threshold": 0.5,
            "min_total_cost": 0.0,
            "baseline_cost_at_0_5": 0.0,
            "curve": [],
        }

    curve: list[dict[str, float]] = []
    best_threshold = 0.5
    best_cost = float("inf")
    baseline_cost = 0.0

    for thr in np.round(np.linspace(0.10, 0.90, 17), 2):
        preds = (p >= thr).astype(int)
        fp = int(np.sum((preds == 1) & (y == 0)))
        fn = int(np.sum((preds == 0) & (y == 1)))
        tp = int(np.sum((preds == 1) & (y == 1)))
        total_cost = round(fp * false_positive_cost + fn * false_negative_cost, 2)
        precision = round(tp / max(1, tp + fp), 4)
        recall = round(tp / max(1, tp + fn), 4)

        curve.append(
            {
                "threshold": float(thr),
                "total_cost": total_cost,
                "precision": precision,
                "recall": recall,
            }
        )
        if abs(float(thr) - 0.5) < 1e-6:
            baseline_cost = total_cost
        if total_cost < best_cost:
            best_cost = total_cost
            best_threshold = float(thr)

    return {
        "optimal_threshold": best_threshold,
        "min_total_cost": best_cost,
        "baseline_cost_at_0_5": baseline_cost,
        "estimated_savings": round(max(0.0, baseline_cost - best_cost), 2),
        "false_positive_cost": false_positive_cost,
        "false_negative_cost": false_negative_cost,
        "curve": curve,
    }


def detect_anomalies_isolation_forest(
    records: list[dict[str, Any]],
    *,
    contamination: float = 0.12,
    random_state: int = 42,
) -> list[dict[str, Any]]:
    """Run unsupervised Isolation Forest over transaction feature dicts."""
    if len(records) < 5:
        return []

    matrix = np.array(
        [
            [
                float(r["amount_usd"]),
                float(np.log1p(max(0.0, r["amount_usd"]))),
                float(r["hour_of_day"]),
                float(r["is_cross_border"]),
                float(r["is_high_risk_channel"]),
            ]
            for r in records
        ],
        dtype=float,
    )
    scaler = StandardScaler()
    scaled = scaler.fit_transform(matrix)

    model = IsolationForest(
        n_estimators=100,
        contamination=min(0.45, max(0.02, contamination)),
        random_state=random_state,
    )
    labels = model.fit_predict(scaled)
    raw_scores = -model.score_samples(scaled)  # Higher means more anomalous

    min_s = float(np.min(raw_scores))
    max_s = float(np.max(raw_scores))
    span = max(1e-6, max_s - min_s)

    flagged: list[dict[str, Any]] = []
    for rec, lbl, score in zip(records, labels, raw_scores, strict=True):
        normalized = round(((float(score) - min_s) / span) * 100.0, 2)
        if lbl == -1 or normalized >= 70.0:
            flagged.append(
                {
                    "transaction_id": rec["transaction_id"],
                    "transaction_ref": rec["transaction_ref"],
                    "amount_usd": rec["amount_usd"],
                    "anomaly_score": normalized,
                    "is_outlier": bool(lbl == -1),
                }
            )
    flagged.sort(key=lambda item: item["anomaly_score"], reverse=True)
    return flagged


def cluster_customer_personas(
    customer_rows: list[dict[str, Any]],
    *,
    n_clusters: int = 4,
    random_state: int = 42,
) -> list[dict[str, Any]]:
    """Segment customers into behavioral spending personas using K-Means."""
    if not customer_rows:
        return []

    k = min(max(1, n_clusters), len(customer_rows))
    matrix = np.array(
        [
            [
                float(c["tx_count"]),
                float(c["total_spend_usd"]),
                float(c["avg_ticket_usd"]),
                float(c["suspicious_ratio"]),
            ]
            for c in customer_rows
        ],
        dtype=float,
    )
    scaled = StandardScaler().fit_transform(matrix)
    km = KMeans(n_clusters=k, n_init=10, random_state=random_state)
    cluster_ids = km.fit_predict(scaled)

    # Order clusters by average total spend so labels are deterministic and interpretable
    cluster_spend: dict[int, float] = {}
    for cid in range(k):
        members = [r["total_spend_usd"] for r, c in zip(customer_rows, cluster_ids, strict=True) if c == cid]
        cluster_spend[cid] = float(np.mean(members)) if members else 0.0

    ordered_cids = sorted(cluster_spend, key=lambda c: cluster_spend[c], reverse=True)
    persona_names = ["Enterprise Whale", "High-Growth Core", "Steady Retail", "Low-Activity / Dormant"]
    cid_to_persona = {
        cid: persona_names[min(idx, len(persona_names) - 1)]
        for idx, cid in enumerate(ordered_cids)
    }

    output: list[dict[str, Any]] = []
    for row, cid in zip(customer_rows, cluster_ids, strict=True):
        output.append(
            {
                **row,
                "cluster_id": int(cid),
                "persona": cid_to_persona[int(cid)],
            }
        )
    return output
