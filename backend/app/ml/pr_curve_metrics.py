"""Precision-Recall curve, PR-AUC, and F-beta summary metrics for imbalanced fraud."""

from __future__ import annotations

from sklearn.metrics import average_precision_score, fbeta_score, precision_recall_curve


def compute_pr_summary(
    y_true: list[int],
    y_prob: list[float],
    threshold: float = 0.5,
    beta: float = 2.0,
) -> dict[str, object]:
    """Compute PR-AUC, F-beta at *threshold*, and sampled PR curve points."""
    precision, recall, _thresholds = precision_recall_curve(y_true, y_prob)
    pr_auc = float(average_precision_score(y_true, y_prob))
    preds = [1 if p >= threshold else 0 for p in y_prob]
    f_beta = float(fbeta_score(y_true, preds, beta=beta, zero_division=0))

    return {
        "pr_auc": round(pr_auc, 6),
        "f_beta": round(f_beta, 6),
        "beta": beta,
        "point_count": len(precision),
        "curve": [
            {"precision": round(float(p), 4), "recall": round(float(r), 4)}
            for p, r in zip(precision, recall)
        ],
    }
