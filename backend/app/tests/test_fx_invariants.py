"""Property-style invariant tests for FX conversion and ETL normalization."""

from __future__ import annotations

from pathlib import Path
import random
import sys

BACKEND_DIR = Path(__file__).resolve().parents[2]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.services.etl_gateway_normalizer import FX_TO_USD, normalize_gateway_record  # noqa: E402


def test_fx_normalization_monotonicity_and_non_negativity() -> None:
    rng = random.Random(101)
    for currency in FX_TO_USD:
        amounts = sorted(rng.randint(100, 100_000) for _ in range(10))
        usd_values: list[float] = []
        for idx, amt in enumerate(amounts):
            rec = normalize_gateway_record(
                "stripe",
                {
                    "id": f"ch_{currency}_{idx}",
                    "amount": amt,
                    "currency": currency,
                    "status": "succeeded",
                    "created": 1765411200,
                    "metadata": {"transaction_ref": f"TX-{currency}-{idx}"},
                },
            )
            assert rec.amount_usd >= 0.0
            usd_values.append(rec.amount_usd)
        assert usd_values == sorted(usd_values)
