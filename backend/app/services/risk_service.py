"""Financial risk scoring engine combining deterministic compliance rules and ML scores."""

from __future__ import annotations

from collections import Counter
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models.customer import Customer
from app.models.fraud import RiskScore
from app.models.transaction import Transaction

HIGH_RISK_COUNTRIES = {"NG", "RU", "KP", "IR", "VE"}
ELEVATED_COUNTRIES = {"AE", "SG", "KY", "PA"}
HIGH_RISK_CATEGORIES = {"crypto_exchange", "luxury_retail", "gambling", "wire_transfer"}


def compute_rule_risk(
    *,
    amount_usd: float,
    channel: str,
    merchant_category: str,
    country: str,
    customer: Customer | None,
    recent_tx_count_24h: int = 0,
) -> tuple[float, list[str]]:
    """Compute explainable deterministic rule risk score (0-100) and indicators."""
    score = 10.0
    indicators: list[str] = []

    if amount_usd >= 25000:
        score += 36.0
        indicators.append("Very large transaction value >= $25,000 USD")
    elif amount_usd >= 10000:
        score += 24.0
        indicators.append("High transaction value >= $10,000 USD")
    elif amount_usd >= 5000:
        score += 12.0
        indicators.append("Elevated transaction value >= $5,000 USD")

    if channel in {"crypto", "wire"}:
        score += 18.0
        indicators.append(f"High-velocity irreversible channel: {channel}")
    elif channel == "online":
        score += 8.0
        indicators.append("Card-not-present online channel")

    if merchant_category in HIGH_RISK_CATEGORIES:
        score += 16.0
        indicators.append(f"High-risk merchant category: {merchant_category}")

    country_upper = country.upper()
    if country_upper in HIGH_RISK_COUNTRIES:
        score += 22.0
        indicators.append(f"High-risk jurisdiction: {country_upper}")
    elif country_upper in ELEVATED_COUNTRIES:
        score += 10.0
        indicators.append(f"Cross-border hub jurisdiction: {country_upper}")

    if customer is not None:
        if country_upper != customer.country.upper():
            score += 14.0
            indicators.append(
                f"Geo-mismatch: transaction in {country_upper} vs customer home {customer.country.upper()}"
            )
        if customer.risk_tier == "high":
            score += 12.0
            indicators.append("Customer profile classified as high risk tier")
        if customer.kyc_status == "flagged":
            score += 15.0
            indicators.append("Customer KYC status is flagged")

    if recent_tx_count_24h >= 5:
        score += 15.0
        indicators.append(f"High 24h velocity ({recent_tx_count_24h} recent transactions)")

    if not indicators:
        indicators.append("Normal baseline transaction profile")

    return min(99.0, round(score, 1)), indicators


def classify_risk_level(numeric_score: float) -> str:
    """Map 0-100 risk score to categorical tier."""
    settings = get_settings()
    high_cut = settings.default_high_risk_threshold * 100.0
    med_cut = settings.default_medium_risk_threshold * 100.0
    if numeric_score >= 85.0:
        return "critical"
    if numeric_score >= max(65.0, high_cut):
        return "high"
    if numeric_score >= med_cut:
        return "medium"
    return "low"


def score_and_persist_transaction(
    db: Session,
    *,
    transaction: Transaction,
    customer: Customer | None,
    ml_probability: float | None = None,
    recent_tx_count_24h: int = 0,
) -> RiskScore:
    """Compute hybrid rule+ML risk score and persist/update RiskScore row."""
    rule_score, indicators = compute_rule_risk(
        amount_usd=transaction.amount_usd,
        channel=transaction.channel,
        merchant_category=transaction.merchant_category,
        country=transaction.country,
        customer=customer,
        recent_tx_count_24h=recent_tx_count_24h,
    )
    ml_component = round((ml_probability or 0.0) * 100.0, 1)
    if ml_probability is not None:
        combined = round((0.45 * rule_score) + (0.55 * ml_component), 1)
        if ml_probability >= 0.70:
            indicators.append(f"ML fraud classifier probability: {ml_probability:.1%}")
    else:
        combined = rule_score

    combined = min(99.0, max(1.0, combined))
    risk_level = classify_risk_level(combined)

    existing = db.scalar(select(RiskScore).where(RiskScore.transaction_id == transaction.id))
    if existing is not None:
        existing.numeric_score = combined
        existing.risk_level = risk_level
        existing.rule_score = rule_score
        existing.ml_component_score = ml_component
        existing.indicators_json = indicators
        db.flush()
        return existing

    risk = RiskScore(
        transaction_id=transaction.id,
        numeric_score=combined,
        risk_level=risk_level,
        rule_score=rule_score,
        ml_component_score=ml_component,
        indicators_json=indicators,
    )
    db.add(risk)
    db.flush()
    return risk


def get_risk_distribution(db: Session) -> dict[str, Any]:
    """Aggregate risk score distribution and top risk indicators from database."""
    settings = get_settings()
    rows = list(db.scalars(select(RiskScore)).all())
    total = len(rows)
    avg_score = round(sum(r.numeric_score for r in rows) / total, 2) if total else 0.0

    level_counts = Counter(r.risk_level for r in rows)
    indicator_counts: Counter[str] = Counter()
    for row in rows:
        for ind in row.indicators_json or []:
            indicator_counts[ind] += 1

    ordered_levels = ["low", "medium", "high", "critical"]
    distribution = [
        {
            "risk_level": lvl,
            "count": int(level_counts.get(lvl, 0)),
            "percentage": round((level_counts.get(lvl, 0) / total) * 100, 1) if total else 0.0,
        }
        for lvl in ordered_levels
    ]

    top_indicators = [
        {"indicator": name, "count": int(cnt)}
        for name, cnt in indicator_counts.most_common(8)
    ]

    return {
        "high_risk_threshold": settings.default_high_risk_threshold,
        "medium_risk_threshold": settings.default_medium_risk_threshold,
        "total_scored": total,
        "average_score": avg_score,
        "distribution": distribution,
        "top_indicators": top_indicators,
    }
