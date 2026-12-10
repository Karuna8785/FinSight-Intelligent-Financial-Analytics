"""Unit and integration tests for FinSight normalized database models and seeding."""

from __future__ import annotations

from pathlib import Path
import sys

from sqlalchemy import create_engine, inspect, select
from sqlalchemy.orm import Session

BACKEND_DIR = Path(__file__).resolve().parents[2]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.core.security import verify_password  # noqa: E402
from app.database.base import Base  # noqa: E402
from app.database.seed import seed_database  # noqa: E402
from app.models import (  # noqa: E402
    Alert,
    AuditLog,
    Customer,
    Investigation,
    PaymentRecord,
    RiskScore,
    Role,
    Transaction,
    User,
)


def test_all_14_tables_created_with_expected_names() -> None:
    engine = create_engine("sqlite:///:memory:", future=True)
    Base.metadata.create_all(bind=engine)
    inspector = inspect(engine)
    tables = set(inspector.get_table_names())
    expected = {
        "roles",
        "users",
        "customers",
        "transactions",
        "model_versions",
        "fraud_predictions",
        "risk_scores",
        "investigations",
        "investigation_notes",
        "payment_records",
        "reconciliation_results",
        "financial_reports",
        "alerts",
        "audit_logs",
    }
    assert expected.issubset(tables)


def test_seed_database_is_idempotent_and_hashes_passwords() -> None:
    engine = create_engine("sqlite:///:memory:", future=True)
    Base.metadata.create_all(bind=engine)

    with Session(engine) as db:
        first = seed_database(db)
        assert first["roles"] == 4
        assert first["users"] == 4
        assert first["customers"] == 10
        assert first["transactions"] == 180

        second = seed_database(db)
        assert second == {}

        admin = db.scalar(select(User).where(User.email == "admin@finsight.local"))
        assert admin is not None
        assert admin.hashed_password != "FinSightAdmin!2026"
        assert verify_password("FinSightAdmin!2026", admin.hashed_password)
        assert admin.role.name == "admin"

        tx_count = db.query(Transaction).count()
        risk_count = db.query(RiskScore).count()
        alert_count = db.query(Alert).count()
        inv_count = db.query(Investigation).count()
        pay_count = db.query(PaymentRecord).count()
        audit_count = db.query(AuditLog).count()

        assert tx_count == 180
        assert risk_count == 180
        assert alert_count == 12
        assert inv_count == 4
        assert pay_count > 100
        assert audit_count >= 1
        assert db.query(Role).count() == 4
        assert db.query(Customer).count() == 10
