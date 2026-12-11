"""ETL normalizer for heterogeneous external payment gateway payloads."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from typing import Any

ZERO_DECIMAL_CURRENCIES = {"JPY", "KRW", "VND"}

FX_TO_USD: dict[str, float] = {
    "USD": 1.0,
    "EUR": 1.08,
    "GBP": 1.27,
    "INR": 0.012,
    "JPY": 0.0067,
    "CAD": 0.74,
    "AUD": 0.66,
}

STATUS_MAP: dict[str, str] = {
    "succeeded": "settled",
    "captured": "settled",
    "settled": "settled",
    "paid": "settled",
    "completed": "settled",
    "authorized": "pending",
    "pending": "pending",
    "processing": "pending",
    "failed": "failed",
    "declined": "failed",
    "refunded": "refunded",
    "chargeback": "disputed",
    "disputed": "disputed",
}


@dataclass(frozen=True)
class NormalizedPaymentRecord:
    """Canonical FinSight payment settlement record."""

    external_payment_id: str
    transaction_ref: str
    gateway_name: str
    amount_major: float
    currency: str
    amount_usd: float
    fee_usd: float
    settlement_status: str
    settled_at_utc: str

    def to_dict(self) -> dict[str, Any]:
        """Serialize normalized record to a plain dictionary."""
        return asdict(self)


def _minor_to_major(amount_minor: int | float, currency: str) -> float:
    divisor = 1.0 if currency in ZERO_DECIMAL_CURRENCIES else 100.0
    return round(float(amount_minor) / divisor, 4)


def _to_usd(amount_major: float, currency: str) -> float:
    rate = FX_TO_USD.get(currency)
    if rate is None:
        raise ValueError(f"Unsupported currency for FX normalization: {currency!r}")
    return round(amount_major * rate, 2)


def _parse_utc_iso(value: Any) -> str:
    if isinstance(value, (int, float)):
        return datetime.fromtimestamp(float(value), tz=timezone.utc).isoformat()
    if isinstance(value, str) and value.strip():
        raw = value.strip()
        if raw.endswith("Z"):
            raw = raw[:-1] + "+00:00"
        dt = datetime.fromisoformat(raw)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt.astimezone(timezone.utc).isoformat()
    raise ValueError(f"Invalid timestamp value: {value!r}")


def _map_status(raw_status: Any) -> str:
    key = str(raw_status or "").strip().lower()
    if key not in STATUS_MAP:
        raise ValueError(f"Unrecognized gateway status: {raw_status!r}")
    return STATUS_MAP[key]


def _normalize_stripe(raw: dict[str, Any]) -> NormalizedPaymentRecord:
    currency = str(raw["currency"]).strip().upper()
    amount_major = _minor_to_major(raw["amount"], currency)
    fee_major = _minor_to_major(raw.get("fee", 0), currency)
    return NormalizedPaymentRecord(
        external_payment_id=str(raw["id"]),
        transaction_ref=str(raw["metadata"]["transaction_ref"]),
        gateway_name="stripe",
        amount_major=amount_major,
        currency=currency,
        amount_usd=_to_usd(amount_major, currency),
        fee_usd=_to_usd(fee_major, currency),
        settlement_status=_map_status(raw["status"]),
        settled_at_utc=_parse_utc_iso(raw["created"]),
    )


def _normalize_adyen(raw: dict[str, Any]) -> NormalizedPaymentRecord:
    amount_obj = raw["amount"]
    currency = str(amount_obj["currency"]).strip().upper()
    amount_major = _minor_to_major(amount_obj["value"], currency)
    fee_major = _minor_to_major(raw.get("processing_fee_minor", 0), currency)
    return NormalizedPaymentRecord(
        external_payment_id=str(raw["pspReference"]),
        transaction_ref=str(raw["merchantReference"]),
        gateway_name="adyen",
        amount_major=amount_major,
        currency=currency,
        amount_usd=_to_usd(amount_major, currency),
        fee_usd=_to_usd(fee_major, currency),
        settlement_status=_map_status(raw["eventCode"]),
        settled_at_utc=_parse_utc_iso(raw["eventDate"]),
    )


def _normalize_razorpay(raw: dict[str, Any]) -> NormalizedPaymentRecord:
    currency = str(raw["currency"]).strip().upper()
    amount_major = _minor_to_major(raw["amount_paise"], currency)
    fee_major = _minor_to_major(raw.get("fee_paise", 0), currency)
    return NormalizedPaymentRecord(
        external_payment_id=str(raw["payment_id"]),
        transaction_ref=str(raw["receipt"]),
        gateway_name="razorpay",
        amount_major=amount_major,
        currency=currency,
        amount_usd=_to_usd(amount_major, currency),
        fee_usd=_to_usd(fee_major, currency),
        settlement_status=_map_status(raw["status"]),
        settled_at_utc=_parse_utc_iso(raw["created_at"]),
    )


def _normalize_ach_batch(raw: dict[str, Any]) -> NormalizedPaymentRecord:
    currency = str(raw.get("currency", "USD")).strip().upper()
    amount_major = round(float(raw["amount"]), 4)
    fee_major = round(float(raw.get("fee", 0.0)), 4)
    return NormalizedPaymentRecord(
        external_payment_id=str(raw["trace_number"]),
        transaction_ref=str(raw["reference"]),
        gateway_name="ach_batch",
        amount_major=amount_major,
        currency=currency,
        amount_usd=_to_usd(amount_major, currency),
        fee_usd=_to_usd(fee_major, currency),
        settlement_status=_map_status(raw["status"]),
        settled_at_utc=_parse_utc_iso(raw["settled_at"]),
    )


_GATEWAY_ADAPTERS = {
    "stripe": _normalize_stripe,
    "adyen": _normalize_adyen,
    "razorpay": _normalize_razorpay,
    "ach_batch": _normalize_ach_batch,
}


def normalize_gateway_record(gateway: str, raw: dict[str, Any]) -> NormalizedPaymentRecord:
    """Normalize a single raw payment payload from *gateway* into canonical form."""
    key = gateway.strip().lower()
    adapter = _GATEWAY_ADAPTERS.get(key)
    if adapter is None:
        raise ValueError(f"Unsupported payment gateway: {gateway!r}")
    return adapter(raw)


def normalize_gateway_batch(gateway: str, records: list[dict[str, Any]]) -> dict[str, Any]:
    """Normalize a batch of gateway payloads, separating valid records from rejected ones."""
    normalized: list[dict[str, Any]] = []
    rejected: list[dict[str, Any]] = []
    for index, raw in enumerate(records):
        try:
            item = normalize_gateway_record(gateway, raw)
            normalized.append(item.to_dict())
        except (KeyError, TypeError, ValueError) as exc:
            rejected.append({"index": index, "error": str(exc), "raw": raw})

    return {
        "gateway": gateway.strip().lower(),
        "total_input": len(records),
        "normalized_count": len(normalized),
        "rejected_count": len(rejected),
        "normalized": normalized,
        "rejected": rejected,
    }
