"""Cold-storage archival job for aged transactions with open-investigation protection."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
import gzip
import json
from pathlib import Path
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.investigation import Investigation
from app.models.transaction import Transaction


def archive_old_transactions(
    db: Session,
    archive_dir: Path,
    retention_days: int = 365,
    batch_size: int = 500,
    dry_run: bool = True,
    protect_open_investigations: bool = True,
    now: datetime | None = None,
) -> dict[str, Any]:
    """Identify and optionally archive/purge transactions older than *retention_days*."""
    if retention_days < 1:
        raise ValueError(f"retention_days must be >= 1, got {retention_days}")
    if batch_size < 1:
        raise ValueError(f"batch_size must be >= 1, got {batch_size}")

    ref_now = now or datetime.now(timezone.utc)
    cutoff = ref_now - timedelta(days=retention_days)

    query = select(Transaction).where(Transaction.transaction_time < cutoff)
    if protect_open_investigations:
        open_tx_ids = select(Investigation.transaction_id).where(
            Investigation.status.in_(["open", "in_review", "escalated"])
        )
        query = query.where(Transaction.id.notin_(open_tx_ids))

    candidates = list(db.scalars(query.order_by(Transaction.transaction_time.asc()).limit(batch_size)))

    if dry_run or not candidates:
        return {
            "dry_run": dry_run,
            "cutoff_utc": cutoff.isoformat(),
            "candidate_count": len(candidates),
            "archived_count": 0,
            "archive_file": None,
        }

    archive_dir.mkdir(parents=True, exist_ok=True)
    stamp = ref_now.strftime("%Y%m%dT%H%M%SZ")
    archive_path = archive_dir / f"transactions_archive_{stamp}.jsonl.gz"

    with gzip.open(archive_path, "wt", encoding="utf-8") as gz_file:
        for tx in candidates:
            record = {
                "id": tx.id,
                "transaction_ref": tx.transaction_ref,
                "customer_id": tx.customer_id,
                "merchant_name": tx.merchant_name,
                "merchant_category": tx.merchant_category,
                "amount_usd": tx.amount_usd,
                "original_currency": tx.original_currency,
                "status": tx.status,
                "is_suspicious": tx.is_suspicious,
                "transaction_time": tx.transaction_time.isoformat(),
            }
            gz_file.write(json.dumps(record) + "\n")

    for tx in candidates:
        db.delete(tx)
    db.commit()

    return {
        "dry_run": False,
        "cutoff_utc": cutoff.isoformat(),
        "candidate_count": len(candidates),
        "archived_count": len(candidates),
        "archive_file": str(archive_path),
    }
