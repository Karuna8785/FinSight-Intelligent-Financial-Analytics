"""Idempotent database seed script for FinSight.

Populates roles, demo accounts (with bcrypt password hashes), customers,
multi-month multi-currency transactions, external payment records,
risk scores, investigations, alerts, and initial audit trail entries.
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
import random

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.security import hash_password
from app.database.base import Base
from app.database.session import SessionLocal, engine
from app.models import (
    Alert,
    AuditLog,
    Customer,
    Investigation,
    InvestigationNote,
    PaymentRecord,
    RiskScore,
    Role,
    Transaction,
    User,
)

# Clearly labeled simulated FX conversion rates to USD (never represented as live market rates)
SIMULATED_FX_TO_USD: dict[str, float] = {
    "USD": 1.0,
    "EUR": 1.08,
    "GBP": 1.27,
    "CAD": 0.74,
    "INR": 0.012,
    "JPY": 0.0067,
}

ROLE_DEFINITIONS = [
    {
        "name": "admin",
        "description": "Full platform administration, user management, ML model control, and compliance oversight.",
        "permissions_json": ["*"],
    },
    {
        "name": "analyst",
        "description": "Fraud analysis, transaction review, investigation management, and reporting.",
        "permissions_json": [
            "transactions:read",
            "transactions:write",
            "fraud:read",
            "fraud:score",
            "investigations:read",
            "investigations:write",
            "reconciliation:run",
            "reports:generate",
            "alerts:manage",
        ],
    },
    {
        "name": "auditor",
        "description": "Read-only compliance monitoring, audit log inspection, and report export.",
        "permissions_json": [
            "transactions:read",
            "fraud:read",
            "investigations:read",
            "audit:read",
            "reports:generate",
        ],
    },
    {
        "name": "viewer",
        "description": "Executive dashboard and analytics read-only access.",
        "permissions_json": ["dashboard:read", "transactions:read", "reports:read"],
    },
]


def seed_database(db: Session) -> dict[str, int]:
    """Seed initial realistic data idempotently and return created record counts."""
    created_counts: dict[str, int] = {}

    roles_by_name: dict[str, Role] = {}
    for role_def in ROLE_DEFINITIONS:
        role = db.scalar(select(Role).where(Role.name == role_def["name"]))
        if role is None:
            role = Role(**role_def)
            db.add(role)
            db.flush()
            created_counts["roles"] = created_counts.get("roles", 0) + 1
        roles_by_name[role.name] = role

    demo_users = [
        ("admin@finsight.local", "admin", "Elena Vance", "admin", "Platform Security", "FinSightAdmin!2026"),
        ("analyst@finsight.local", "analyst", "Marcus Chen", "analyst", "Fraud Operations", "FinSightAnalyst!2026"),
        ("auditor@finsight.local", "auditor", "Priya Nair", "auditor", "Internal Audit", "FinSightAuditor!2026"),
        ("viewer@finsight.local", "viewer", "David Brooks", "viewer", "Executive Finance", "FinSightViewer!2026"),
    ]
    users_by_name: dict[str, User] = {}
    for email, username, full_name, role_name, dept, raw_pw in demo_users:
        user = db.scalar(select(User).where(User.email == email))
        if user is None:
            user = User(
                email=email,
                username=username,
                full_name=full_name,
                hashed_password=hash_password(raw_pw),
                role_id=roles_by_name[role_name].id,
                department=dept,
                is_active=True,
            )
            db.add(user)
            db.flush()
            created_counts["users"] = created_counts.get("users", 0) + 1
        users_by_name[username] = user

    if db.scalar(select(Customer.id).limit(1)) is not None:
        db.commit()
        return created_counts

    customer_specs = [
        ("CUST-1001", "Aarav Mehta", "aarav.mehta@example.com", "+1-415-555-0101", "US", "corporate", "verified", "low", 184200.0),
        ("CUST-1002", "Sophia Lindqvist", "sophia.l@example.com", "+44-20-7946-0102", "GB", "vip", "verified", "medium", 412500.0),
        ("CUST-1003", "Mateo Silva", "mateo.silva@example.com", "+1-305-555-0103", "US", "sme", "verified", "low", 67900.0),
        ("CUST-1004", "Hannah Weber", "hannah.weber@example.com", "+49-30-5550-0104", "DE", "corporate", "verified", "high", 295400.0),
        ("CUST-1005", "Liam O'Connor", "liam.oc@example.com", "+1-647-555-0105", "CA", "retail", "verified", "low", 24300.0),
        ("CUST-1006", "Yuki Tanaka", "yuki.tanaka@example.com", "+81-3-5550-0106", "JP", "vip", "verified", "low", 530000.0),
        ("CUST-1007", "Nadia Al-Mansoor", "nadia.m@example.com", "+971-4-555-0107", "AE", "corporate", "flagged", "high", 158000.0),
        ("CUST-1008", "Rohan Kapoor", "rohan.kapoor@example.com", "+91-22-5550-0108", "IN", "sme", "verified", "medium", 91500.0),
        ("CUST-1009", "Claire Dubois", "claire.dubois@example.com", "+33-1-5550-0109", "FR", "retail", "verified", "low", 19800.0),
        ("CUST-1010", "Victor Alvarez", "victor.a@example.com", "+1-212-555-0110", "US", "sme", "pending", "medium", 48200.0),
    ]

    customers: list[Customer] = []
    for code, name, email, phone, country, segment, kyc, tier, bal in customer_specs:
        cust = Customer(
            customer_code=code,
            full_name=name,
            email=email,
            phone=phone,
            country=country,
            segment=segment,
            kyc_status=kyc,
            risk_tier=tier,
            account_balance_usd=bal,
        )
        db.add(cust)
        customers.append(cust)
    db.flush()
    created_counts["customers"] = len(customers)

    rng = random.Random(42)
    merchants = [
        ("CloudScale AWS Services", "cloud_services"),
        ("GlobalAir Corporate Travel", "travel"),
        ("Metro Wholesale Supply", "supply_chain"),
        ("Apex Software Licensing", "saas"),
        ("Nordic Freight Logistics", "logistics"),
        ("Vanguard Crypto Exchange", "crypto_exchange"),
        ("Luxury Atelier Geneva", "luxury_retail"),
        ("Prime Merchant Clearing", "financial_services"),
        ("City Utilities & Telecom", "utilities"),
        ("BioMed Diagnostics Lab", "healthcare"),
    ]
    channels = ["card", "wire", "ach", "online", "pos", "crypto"]
    currencies = ["USD", "EUR", "GBP", "CAD", "INR", "JPY"]
    countries = ["US", "GB", "DE", "CA", "IN", "JP", "SG", "NG"]

    now = datetime.now(timezone.utc)
    transactions: list[Transaction] = []

    for idx in range(1, 181):
        cust = customers[idx % len(customers)]
        days_ago = int((180 - idx) * 1.0)
        tx_time = now - timedelta(days=days_ago, hours=rng.randint(0, 23), minutes=rng.randint(0, 59))
        merchant_name, category = merchants[idx % len(merchants)]
        currency = currencies[idx % len(currencies)]
        fx_rate = SIMULATED_FX_TO_USD[currency]

        is_inflow = idx % 4 == 0
        direction = "inflow" if is_inflow else "outflow"
        channel = "wire" if idx % 7 == 0 else channels[idx % len(channels)]

        # Create realistic mix including high-value suspicious transactions
        is_suspicious_seed = idx in {14, 29, 44, 63, 78, 95, 112, 128, 141, 156, 169, 177}
        if is_suspicious_seed:
            amount_usd = round(rng.uniform(11500.0, 48000.0), 2)
            channel = rng.choice(["crypto", "wire", "online"])
            tx_country = rng.choice(["NG", "SG", "AE", "DE"])
            status = "flagged"
            category = rng.choice(["crypto_exchange", "luxury_retail", "financial_services"])
        else:
            amount_usd = round(rng.uniform(45.0, 4600.0) * (1.8 if is_inflow else 1.0), 2)
            tx_country = cust.country
            status = "failed" if idx % 23 == 0 else ("pending" if idx % 19 == 0 else "completed")

        original_amount = round(amount_usd / fx_rate, 2)
        tx = Transaction(
            transaction_ref=f"TXN-2026-{idx:05d}",
            customer_id=cust.id,
            merchant_name=merchant_name,
            merchant_category=category,
            channel=channel,
            country=tx_country,
            original_amount=original_amount,
            original_currency=currency,
            simulated_fx_rate=fx_rate,
            is_simulated_rate=True,
            amount_usd=amount_usd,
            direction=direction,
            status=status,
            is_suspicious=is_suspicious_seed,
            transaction_time=tx_time,
        )
        db.add(tx)
        transactions.append(tx)

    db.flush()
    created_counts["transactions"] = len(transactions)

    # Risk scores, alerts, and initial investigations for suspicious transactions
    analyst_user = users_by_name["analyst"]
    admin_user = users_by_name["admin"]
    inv_counter = 1

    for tx in transactions:
        rule_score = 15.0
        indicators: list[str] = []
        if tx.amount_usd >= 10000:
            rule_score += 35.0
            indicators.append("High transaction amount >= $10,000 USD")
        if tx.channel in {"crypto", "wire"}:
            rule_score += 20.0
            indicators.append(f"Elevated-risk channel: {tx.channel}")
        if tx.merchant_category in {"crypto_exchange", "luxury_retail"}:
            rule_score += 18.0
            indicators.append(f"High-volatility category: {tx.merchant_category}")
        if tx.is_suspicious:
            rule_score = max(rule_score, 78.0)
            indicators.append("Cross-border / anomalous velocity pattern")

        numeric_score = min(99.0, round(rule_score, 1))
        risk_level = (
            "critical"
            if numeric_score >= 85
            else "high"
            if numeric_score >= 65
            else "medium"
            if numeric_score >= 35
            else "low"
        )
        db.add(
            RiskScore(
                transaction_id=tx.id,
                numeric_score=numeric_score,
                risk_level=risk_level,
                rule_score=numeric_score,
                ml_component_score=0.0,
                indicators_json=indicators or ["Standard baseline behavior"],
            )
        )

        if tx.is_suspicious:
            db.add(
                Alert(
                    transaction_id=tx.id,
                    severity="critical" if numeric_score >= 85 else "high",
                    title=f"Suspicious {tx.channel.upper()} activity on {tx.transaction_ref}",
                    message=(
                        f"${tx.amount_usd:,.2f} USD at {tx.merchant_name} ({tx.country}) "
                        f"scored {numeric_score}/100 ({risk_level})."
                    ),
                    status="unread" if inv_counter > 3 else "acknowledged",
                    acknowledged_by_id=None if inv_counter > 3 else analyst_user.id,
                )
            )
            if inv_counter <= 4:
                inv = Investigation(
                    case_number=f"CASE-2026-{inv_counter:04d}",
                    transaction_id=tx.id,
                    customer_id=tx.customer_id,
                    assigned_to_id=analyst_user.id,
                    created_by_id=admin_user.id,
                    title=f"Review anomalous {tx.merchant_category} transfer ({tx.transaction_ref})",
                    priority="critical" if numeric_score >= 85 else "high",
                    status="in_review" if inv_counter <= 2 else "open",
                    evidence_refs_json=[f"log:{tx.transaction_ref}", "fx:simulated-rate-snapshot"],
                    resolution_summary="",
                )
                db.add(inv)
                db.flush()
                db.add(
                    InvestigationNote(
                        investigation_id=inv.id,
                        author_id=analyst_user.id,
                        note_text="Initial automated triage opened due to multi-indicator risk score spike.",
                        evidence_ref=f"risk-score:{tx.transaction_ref}",
                    )
                )
            inv_counter += 1

    # Seed simulated external payment records (matched, mismatched, duplicate, unmatched payment)
    payment_count = 0
    for idx, tx in enumerate(transactions[:120]):
        if idx % 17 == 0:
            # Intentionally omit to simulate unmatched internal transaction
            continue
        settled_amount = tx.amount_usd
        if idx % 19 == 0:
            settled_amount = round(tx.amount_usd + 125.0, 2)  # amount mismatch
        db.add(
            PaymentRecord(
                external_payment_id=f"PAY-EXT-{idx + 1:05d}",
                transaction_ref=tx.transaction_ref,
                gateway_name="Stripe-Sim" if idx % 2 == 0 else "Adyen-Sim",
                amount_usd=settled_amount,
                currency="USD",
                settlement_status="settled",
                settled_at=tx.transaction_time + timedelta(minutes=12),
            )
        )
        payment_count += 1
        if idx % 31 == 0:
            # Duplicate external settlement record
            db.add(
                PaymentRecord(
                    external_payment_id=f"PAY-EXT-DUP-{idx + 1:05d}",
                    transaction_ref=tx.transaction_ref,
                    gateway_name="Stripe-Sim",
                    amount_usd=tx.amount_usd,
                    currency="USD",
                    settlement_status="settled",
                    settled_at=tx.transaction_time + timedelta(minutes=15),
                )
            )
            payment_count += 1

    # Unmatched external payment record with no internal transaction
    db.add(
        PaymentRecord(
            external_payment_id="PAY-EXT-ORPHAN-99001",
            transaction_ref="TXN-UNKNOWN-99001",
            gateway_name="Adyen-Sim",
            amount_usd=1490.00,
            currency="USD",
            settlement_status="settled",
            settled_at=now - timedelta(days=2),
        )
    )
    created_counts["payment_records"] = payment_count + 1

    db.add(
        AuditLog(
            actor_user_id=admin_user.id,
            actor_email=admin_user.email,
            action="DATABASE_SEEDED",
            resource_type="system",
            resource_id="initial",
            details_json={"customers": len(customers), "transactions": len(transactions)},
            ip_address="127.0.0.1",
        )
    )

    db.commit()
    return created_counts


def init_and_seed() -> dict[str, int]:
    """Create tables if needed and run idempotent seed."""
    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        return seed_database(db)


if __name__ == "__main__":
    summary = init_and_seed()
    print("Seed completed:", summary)
