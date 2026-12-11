"""Model and API metric regression baseline gate."""

from __future__ import annotations

from typing import Any


def check_regression_gate(
    baseline_metrics: dict[str, float],
    candidate_metrics: dict[str, float],
    max_drop_pct: float = 2.0,
) -> dict[str, Any]:
    """Verify candidate metrics do not regress beyond *max_drop_pct* from baseline."""
    regressions: list[dict[str, Any]] = []
    for metric, base_val in sorted(baseline_metrics.items()):
        cand_val = float(candidate_metrics.get(metric, 0.0))
        if base_val > 0:
            drop_pct = ((base_val - cand_val) / base_val) * 100.0
            if drop_pct > max_drop_pct:
                regressions.append(
                    {
                        "metric": metric,
                        "baseline": base_val,
                        "candidate": cand_val,
                        "drop_pct": round(drop_pct, 2),
                    }
                )
    return {"passed": not regressions, "regressions": regressions}
