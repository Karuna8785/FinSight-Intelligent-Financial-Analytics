"""Tests for cold-storage transaction archival service."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
import gzip
import json
from pathlib import Path
import sys

from sqlalchemy.orm import Session

BACKEND_DIR = Path(__file__).resolve().parents[2]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.models.investigation import Investigation  # noqa: E402
from app.models.transaction import Transaction  # noqa: E402
from app.services.cold_archival_service import archive_old_transactions  # noqa: E402


def test_cold_archival_dry_run_and_execute_respects_open_investigations(
    db_session: Session, tmp_path: Path
) -> None:
    now = datetime(2026, 12, 11, tzinfo=timezone.utc)
    old_time = now - timedelta(days=400)

    # Mark two transactions as aged (> 365 days), one with an open investigation
    txs = db_session.query(Transaction).order_by(Transaction.id.asc()).limit(2).all()
    assert len(txs) == 2
    for tx in txs:
        tx.transaction_time = old_time
    db_session.add(
        Investigation(
            case_number="CASE-ARCH-PROTECT",
            transaction_id=txs[0].id,
            customer_id=txs[0].customer_id,
            title="Open investigation protecting aged tx",
            priority="high",
            status="open",
        )
    )
    db_session.commit()

    dry = archive_old_transactions(db_session, tmp_path / "archive", retention_days=365, dry_run=True, now=now)
    assert dry["candidate_count"] == 1
    assert dry["archived_count"] == 0
    assert dry["archive_file"] is None

    res = archive_old_transactions(db_session, tmp_path / "archive", retention_days=365, dry_run=False, now=now)
    assert res["archived_count"] == 1
    archive_file = Path(res["archive_file"])
    assert archive_file.exists()

    with gzip.open(archive_file, "rt", encoding="utf-8") as fh:
        lines = [json.loads(line) for line in fh]
    assert len(lines) == 1
    assert lines[0]["id"] == txs[1].id

    assert db_session.get(Transaction, txs[0].id) is not None
    assert db_session.get(Transaction, txs[1].id) is None
