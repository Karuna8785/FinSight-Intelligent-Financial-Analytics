# FinSight API Cookbook

Base URL: `http://127.0.0.1:8000/api/v1`

## 1. Authenticate & Rotate Refresh Tokens

```bash
curl -s -X POST http://127.0.0.1:8000/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{"identifier":"analyst@finsight.local","password":"FinSightAnalyst!2026"}'
```

Rotate refresh token:

```bash
curl -s -X POST http://127.0.0.1:8000/api/v1/auth/refresh \
  -H "Content-Type: application/json" \
  -d '{"refresh_token":"<REFRESH_TOKEN>"}'
```

## 2. Create Idempotent Transaction

```bash
curl -s -X POST http://127.0.0.1:8000/api/v1/transactions \
  -H "Authorization: Bearer <ACCESS_TOKEN>" \
  -H "Idempotency-Key: tx-2026-0001" \
  -H "Content-Type: application/json" \
  -d '{
    "customer_id": 1,
    "merchant_name": "CloudOps",
    "merchant_category": "saas",
    "channel": "card",
    "country": "US",
    "original_amount": 499.00,
    "original_currency": "USD",
    "direction": "outflow"
  }'
```

## 3. Issue Scoped Institutional API Key

```bash
curl -s -X POST http://127.0.0.1:8000/api/v1/api-keys \
  -H "Authorization: Bearer <ADMIN_ACCESS_TOKEN>" \
  -H "Content-Type: application/json" \
  -d '{"name":"Gateway Ingestor","scopes":["transactions:read","transactions:write"]}'
```

## 4. Simulate Configurable Fraud Rules

```bash
curl -s -X POST http://127.0.0.1:8000/api/v1/rules/simulate \
  -H "Authorization: Bearer <ACCESS_TOKEN>" \
  -H "Content-Type: application/json" \
  -d '{"amount_usd":7500,"tx_count_24h":6,"country":"GB","customer_country":"US","channel":"wire","hour_of_day":2}'
```

## 5. Verify Audit Hash Chain & Export SAR Dossier

```bash
curl -s http://127.0.0.1:8000/api/v1/compliance/audit-chain/verify \
  -H "Authorization: Bearer <AUDITOR_ACCESS_TOKEN>"

curl -s "http://127.0.0.1:8000/api/v1/compliance/sar/1?mask_pii=true" \
  -H "Authorization: Bearer <AUDITOR_ACCESS_TOKEN>"
```
