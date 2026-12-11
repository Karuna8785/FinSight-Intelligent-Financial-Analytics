"""Add composite performance indexes for high-frequency FinSight queries.

Revision ID: 0002_composite_indexes
Revises: 0001_initial_schema
Create Date: 2026-12-11
"""

from __future__ import annotations

from alembic import op

revision = "0002_composite_indexes"
down_revision = "0001_initial_schema"
branch_labels = None
depends_on = None

COMPOSITE_INDEXES: tuple[tuple[str, str, list[str]], ...] = (
    ("ix_transactions_country_currency", "transactions", ["country", "original_currency"]),
    ("ix_transactions_channel_time", "transactions", ["channel", "transaction_time"]),
    ("ix_investigations_status_priority", "investigations", ["status", "priority"]),
    ("ix_investigations_assigned_status", "investigations", ["assigned_to_id", "status"]),
    ("ix_payment_records_gateway_status", "payment_records", ["gateway_name", "settlement_status"]),
    ("ix_reconciliation_batch_status", "reconciliation_results", ["batch_id", "match_status"]),
)


def upgrade() -> None:
    """Create composite indexes for analytics, investigations, and reconciliation."""
    for index_name, table_name, columns in COMPOSITE_INDEXES:
        op.create_index(index_name, table_name, columns, unique=False)


def downgrade() -> None:
    """Drop composite indexes added in this revision."""
    for index_name, table_name, _columns in reversed(COMPOSITE_INDEXES):
        op.drop_index(index_name, table_name=table_name)
