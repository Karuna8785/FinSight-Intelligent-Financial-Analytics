"""Tests for high-throughput benchmark seed CLI and bulk transaction generator."""

from __future__ import annotations

from pathlib import Path
import sys

from sqlalchemy import create_engine, func, select
from sqlalchemy.orm import Session

BACKEND_DIR = Path(__file__).resolve().parents[2]
REPO_ROOT = BACKEND_DIR.parent
for path_entry in (BACKEND_DIR, REPO_ROOT):
    if str(path_entry) not in sys.path:
        sys.path.insert(0, str(path_entry))

from app.models.transaction import Transaction  # noqa: E402
from scripts.benchmark_seed import main, seed_benchmark_transactions  # noqa: E402


def test_seed_benchmark_transactions_in_batches(db_session: Session) -> None:
    before = db_session.scalar(select(func.count(Transaction.id))) or 0
    summary = seed_benchmark_transactions(db_session, row_count=500, batch_size=150, seed=7)
    after = db_session.scalar(select(func.count(Transaction.id))) or 0

    assert summary["inserted_rows"] == 500
    assert summary["rows_per_second"] > 0
    assert after - before == 500


def test_benchmark_seed_cli_entrypoint(tmp_path: Path) -> None:
    db_file = tmp_path / "bench_cli.db"
    db_url = f"sqlite:///{db_file.as_posix()}"
    exit_code = main(["--rows", "200", "--batch-size", "50", "--seed", "11", "--db-url", db_url])
    assert exit_code == 0

    engine = create_engine(db_url, future=True)
    try:
        with Session(engine) as db:
            count = db.scalar(select(func.count(Transaction.id)))
            assert count == 200
    finally:
        engine.dispose()
