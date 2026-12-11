"""Unit tests for the multi-gateway ETL payment normalizer."""

from __future__ import annotations

from pathlib import Path
import sys

import pytest

BACKEND_DIR = Path(__file__).resolve().parents[2]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.services.etl_gateway_normalizer import (  # noqa: E402
    normalize_gateway_batch,
    normalize_gateway_record,
)


def test_normalize_stripe_and_zero_decimal_jpy() -> None:
    stripe_usd = normalize_gateway_record(
        "stripe",
        {
            "id": "ch_1001",
            "amount": 25050,
            "fee": 750,
            "currency": "usd",
            "status": "succeeded",
            "created": 1765411200,
            "metadata": {"transaction_ref": "TX-1001"},
        },
    )
    assert stripe_usd.amount_major == 250.5
    assert stripe_usd.amount_usd == 250.5
    assert stripe_usd.fee_usd == 7.5
    assert stripe_usd.settlement_status == "settled"
    assert stripe_usd.settled_at_utc.endswith("+00:00")

    stripe_jpy = normalize_gateway_record(
        "stripe",
        {
            "id": "ch_jpy_1",
            "amount": 10000,
            "currency": "JPY",
            "status": "pending",
            "created": "2026-12-10T10:00:00Z",
            "metadata": {"transaction_ref": "TX-JPY-1"},
        },
    )
    assert stripe_jpy.amount_major == 10000.0
    assert stripe_jpy.amount_usd == 67.0
    assert stripe_jpy.settlement_status == "pending"


def test_normalize_adyen_razorpay_and_ach_batch() -> None:
    adyen = normalize_gateway_record(
        "adyen",
        {
            "pspReference": "88160001",
            "merchantReference": "TX-2001",
            "amount": {"currency": "EUR", "value": 10000},
            "processing_fee_minor": 200,
            "eventCode": "captured",
            "eventDate": "2026-12-10T12:30:00+00:00",
        },
    )
    assert adyen.amount_major == 100.0
    assert adyen.amount_usd == 108.0
    assert adyen.settlement_status == "settled"

    razorpay = normalize_gateway_record(
        "razorpay",
        {
            "payment_id": "pay_991",
            "receipt": "TX-3001",
            "amount_paise": 500000,
            "fee_paise": 10000,
            "currency": "INR",
            "status": "captured",
            "created_at": 1765411200,
        },
    )
    assert razorpay.amount_major == 5000.0
    assert razorpay.amount_usd == 60.0

    ach = normalize_gateway_record(
        "ach_batch",
        {
            "trace_number": "ACH-778",
            "reference": "TX-4001",
            "amount": 1250.75,
            "fee": 1.25,
            "currency": "USD",
            "status": "settled",
            "settled_at": "2026-12-11T00:00:00Z",
        },
    )
    assert ach.amount_usd == 1250.75
    assert ach.fee_usd == 1.25


def test_normalize_batch_tracks_rejected_and_unsupported_gateway() -> None:
    batch = normalize_gateway_batch(
        "stripe",
        [
            {
                "id": "ch_ok",
                "amount": 1000,
                "currency": "USD",
                "status": "succeeded",
                "created": 1765411200,
                "metadata": {"transaction_ref": "TX-OK"},
            },
            {
                "id": "ch_bad",
                "amount": 1000,
                "currency": "ZZZ",
                "status": "succeeded",
                "created": 1765411200,
                "metadata": {"transaction_ref": "TX-BAD"},
            },
        ],
    )
    assert batch["normalized_count"] == 1
    assert batch["rejected_count"] == 1
    assert batch["rejected"][0]["index"] == 1

    with pytest.raises(ValueError, match="Unsupported payment gateway"):
        normalize_gateway_record("unknown_gw", {})
