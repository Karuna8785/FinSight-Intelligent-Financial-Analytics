"""High-throughput benchmark seed CLI for FinSight (supports 100k+ transaction rows)."""

from __future__ import annotations

import argparse
from datetime import datetime, timedelta, timezone
from pathlib import Path
import random
import sys
import time
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.orm import Session

REPO_ROOT = Path(__file__).resolve().parents[1]
BACKEND_DIR = REPO_ROOT / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.database.base import Base  # noqa: E402
from app.database.session import build_engine  # noqa: E402
from app.models.customer import Customer  # noqa: E402
from app.models.transaction import Transaction  # noqa: E402

_CATEGORIES = ("saas", "cloud", "travel", "payroll", "retail", "fintech")
_CURRENCIES = (("USD", 1.0), ("EUR", 1.08), ("GBP", 1.27), ("INR", 0.012))
_CHANNELS = ("card", "ach", "wire", "wallet")
_COUNTRIES = ("US", "GB", "DE", "IN", "CA")


def _ensure_benchmark_customers(db: Session, count: int = 10) -> list[int]:
    existing_ids = list(db.scalars(select(Customer.id).order_by(Customer.id.asc())))
    if existing_ids:
        return existing_ids

    created: list[Customer] = []
    for idx in range(count):
        created.append(
            Customer(
                customer_code=f"BENCH-CUST-{idx:04d}",
                full_name=f"Benchmark Customer {idx}",
                email=f"bench{idx}@finsight.local",
                phone=f"+1-555-010{idx:02d}",
                country=_COUNTRIES[idx % len(_COUNTRIES)],
                segment="enterprise" if idx % 3 == 0 else "smb",
                kyc_status="verified",
            )
        )
    db.add_all(created)
    db.flush()
    return [c.id for c in created]


def seed_benchmark_transactions(
    db: Session,
    row_count: int = 100_000,
    batch_size: int = 2_000,
    seed: int = 42,
    prefix: str = "BENCH",
) -> dict[str, Any]:
    """Bulk-insert *row_count* synthetic transactions in *batch_size* chunks."""
    if row_count < 1:
        raise ValueError(f"row_count must be >= 1, got {row_count}")
    if batch_size < 1:
        raise ValueError(f"batch_size must be >= 1, got {batch_size}")

    rng = random.Random(seed)
    customer_ids = _ensure_benchmark_customers(db)
    base_time = datetime(2026, 1, 1, tzinfo=timezone.utc)
    existing_max_id = db.scalar(select(func.coalesce(func.max(Transaction.id), 0))) or 0

    started = time.perf_counter()
    inserted = 0

    for offset in range(0, row_count, batch_size):
        chunk_len = min(batch_size, row_count - offset)
        mappings: list[dict[str, Any]] = []
        for idx in range(chunk_len):
            seq = existing_max_id + offset + idx + 1
            currency, fx_rate = _CURRENCIES[rng.randrange(len(_CURRENCIES))]
            orig_amount = round(rng.uniform(15.0, 4500.0), 2)
            tx_time = base_time + timedelta(minutes=rng.randrange(0, 365 * 24 * 60))
            is_suspicious = rng.random() < 0.04
            mappings.append(
                {
                    "transaction_ref": f"{prefix}-{seed}-{seq:08d}",
                    "customer_id": customer_ids[rng.randrange(len(customer_ids))],
                    "merchant_name": f"Merchant-{rng.randrange(1, 200):03d}",
                    "merchant_category": _CATEGORIES[rng.randrange(len(_CATEGORIES))],
                    "channel": _CHANNELS[rng.randrange(len(_CHANNELS))],
                    "country": _COUNTRIES[rng.randrange(len(_COUNTRIES))],
                    "original_amount": orig_amount,
                    "original_currency": currency,
                    "simulated_fx_rate": fx_rate,
                    "is_simulated_rate": True,
                    "amount_usd": round(orig_amount * fx_rate, 2),
                    "direction": "outflow",
                    "status": "flagged" if is_suspicious else "completed",
                    "is_suspicious": is_suspicious,
                    "transaction_time": tx_time,
                    "created_at": tx_time,
                }
            )
        db.bulk_insert_mappings(Transaction, mappings)
        db.commit()
        inserted += chunk_len

    elapsed = max(time.perf_counter() - started, 1e-6)
    return {
        "inserted_rows": inserted,
        "batch_size": batch_size,
        "seed": seed,
        "elapsed_seconds": round(elapsed, 4),
        "rows_per_second": round(inserted / elapsed, 2),
    }


def main(argv: list[str] | None = None) -> int:
    """CLI entrypoint for benchmark dataset seeding."""
    parser = argparse.ArgumentParser(description="Seed FinSight benchmark transactions.")
    parser.add_argument("--rows", type=int, default=100_000, help="Number of rows to insert.")
    parser.add_argument("--batch-size", type=int, default=2_000, help="Bulk insert chunk size.")
    parser.add_argument("--seed", type=int, default=42, help="Deterministic RNG seed.")
    parser.add_argument("--db-url", type=str, default=None, help="Optional SQLAlchemy DB URL.")
    args = parser.parse_args(argv)

    engine = build_engine(args.db_url)
    Base.metadata.create_all(bind=engine)
    try:
        with Session(engine) as db:
            summary = seed_benchmark_transactions(
                db,
                row_count=args.rows,
                batch_size=args.batch_size,
                seed=args.seed,
            )
        print(summary)
    finally:
        engine.dispose()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
