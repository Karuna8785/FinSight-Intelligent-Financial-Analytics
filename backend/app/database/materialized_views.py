"""PostgreSQL materialized executive KPI views and SQLAlchemy snapshot builder."""

from __future__ import annotations

from dataclasses import dataclass

from sqlalchemy import case, func, select
from sqlalchemy.orm import Session

from app.models.reconciliation import ReconciliationResult
from app.models.transaction import Transaction


@dataclass(frozen=True)
class MaterializedViewSpec:
    """Definition of a PostgreSQL materialized view for executive KPIs."""

    name: str
    unique_index_sql: str
    create_sql: str


EXECUTIVE_MATERIALIZED_VIEWS: tuple[MaterializedViewSpec, ...] = (
    MaterializedViewSpec(
        name="mv_daily_transaction_kpis",
        unique_index_sql=(
            "CREATE UNIQUE INDEX IF NOT EXISTS ux_mv_daily_tx_kpis_day "
            "ON mv_daily_transaction_kpis (tx_day);"
        ),
        create_sql=(
            "CREATE MATERIALIZED VIEW IF NOT EXISTS mv_daily_transaction_kpis AS\n"
            "SELECT\n"
            "    DATE(transaction_time) AS tx_day,\n"
            "    COUNT(*) AS total_count,\n"
            "    COALESCE(SUM(amount_usd), 0.0) AS total_volume_usd,\n"
            "    SUM(CASE WHEN is_suspicious THEN 1 ELSE 0 END) AS suspicious_count,\n"
            "    COALESCE(AVG(amount_usd), 0.0) AS avg_amount_usd\n"
            "FROM transactions\n"
            "GROUP BY DATE(transaction_time);"
        ),
    ),
    MaterializedViewSpec(
        name="mv_merchant_risk_summary",
        unique_index_sql=(
            "CREATE UNIQUE INDEX IF NOT EXISTS ux_mv_merchant_risk_cat "
            "ON mv_merchant_risk_summary (merchant_category);"
        ),
        create_sql=(
            "CREATE MATERIALIZED VIEW IF NOT EXISTS mv_merchant_risk_summary AS\n"
            "SELECT\n"
            "    merchant_category,\n"
            "    COUNT(*) AS tx_count,\n"
            "    COALESCE(SUM(amount_usd), 0.0) AS total_volume_usd,\n"
            "    SUM(CASE WHEN is_suspicious THEN 1 ELSE 0 END) AS suspicious_count\n"
            "FROM transactions\n"
            "GROUP BY merchant_category;"
        ),
    ),
    MaterializedViewSpec(
        name="mv_reconciliation_health",
        unique_index_sql=(
            "CREATE UNIQUE INDEX IF NOT EXISTS ux_mv_recon_health_status "
            "ON mv_reconciliation_health (match_status);"
        ),
        create_sql=(
            "CREATE MATERIALIZED VIEW IF NOT EXISTS mv_reconciliation_health AS\n"
            "SELECT\n"
            "    match_status,\n"
            "    COUNT(*) AS record_count,\n"
            "    COALESCE(SUM(discrepancy_amount_usd), 0.0) AS total_discrepancy_usd\n"
            "FROM reconciliation_results\n"
            "GROUP BY match_status;"
        ),
    ),
)


def get_materialized_view_ddl(view_name: str | None = None) -> list[str]:
    """Return CREATE MATERIALIZED VIEW + unique index DDL statements."""
    specs = EXECUTIVE_MATERIALIZED_VIEWS
    if view_name is not None:
        specs = tuple(s for s in specs if s.name == view_name)
        if not specs:
            raise ValueError(f"Unknown materialized view: {view_name!r}")
    statements: list[str] = []
    for spec in specs:
        statements.append(spec.create_sql)
        statements.append(spec.unique_index_sql)
    return statements


def get_refresh_statements(concurrent: bool = True) -> list[str]:
    """Return PostgreSQL REFRESH MATERIALIZED VIEW statements."""
    mode = "CONCURRENTLY " if concurrent else ""
    return [f"REFRESH MATERIALIZED VIEW {mode}{spec.name};" for spec in EXECUTIVE_MATERIALIZED_VIEWS]


def compute_executive_kpi_snapshot(db: Session) -> dict[str, list[dict[str, object]]]:
    """Compute portable executive KPI aggregations matching the materialized views."""
    daily_rows = db.execute(
        select(
            func.date(Transaction.transaction_time).label("tx_day"),
            func.count(Transaction.id).label("total_count"),
            func.coalesce(func.sum(Transaction.amount_usd), 0.0).label("total_volume_usd"),
            func.sum(case((Transaction.is_suspicious.is_(True), 1), else_=0)).label(
                "suspicious_count"
            ),
            func.coalesce(func.avg(Transaction.amount_usd), 0.0).label("avg_amount_usd"),
        )
        .group_by(func.date(Transaction.transaction_time))
        .order_by(func.date(Transaction.transaction_time))
    ).all()

    merchant_rows = db.execute(
        select(
            Transaction.merchant_category,
            func.count(Transaction.id).label("tx_count"),
            func.coalesce(func.sum(Transaction.amount_usd), 0.0).label("total_volume_usd"),
            func.sum(case((Transaction.is_suspicious.is_(True), 1), else_=0)).label(
                "suspicious_count"
            ),
        )
        .group_by(Transaction.merchant_category)
        .order_by(Transaction.merchant_category)
    ).all()

    recon_rows = db.execute(
        select(
            ReconciliationResult.match_status,
            func.count(ReconciliationResult.id).label("record_count"),
            func.coalesce(func.sum(ReconciliationResult.discrepancy_amount_usd), 0.0).label(
                "total_discrepancy_usd"
            ),
        )
        .group_by(ReconciliationResult.match_status)
        .order_by(ReconciliationResult.match_status)
    ).all()

    return {
        "daily_transaction_kpis": [
            {
                "tx_day": str(row.tx_day),
                "total_count": int(row.total_count),
                "total_volume_usd": round(float(row.total_volume_usd), 2),
                "suspicious_count": int(row.suspicious_count or 0),
                "avg_amount_usd": round(float(row.avg_amount_usd), 2),
            }
            for row in daily_rows
        ],
        "merchant_risk_summary": [
            {
                "merchant_category": row.merchant_category,
                "tx_count": int(row.tx_count),
                "total_volume_usd": round(float(row.total_volume_usd), 2),
                "suspicious_count": int(row.suspicious_count or 0),
            }
            for row in merchant_rows
        ],
        "reconciliation_health": [
            {
                "match_status": row.match_status,
                "record_count": int(row.record_count),
                "total_discrepancy_usd": round(float(row.total_discrepancy_usd), 2),
            }
            for row in recon_rows
        ],
    }
