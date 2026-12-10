# FinSight Disaster Recovery & Incident Response Runbook

## 1. Health & Readiness Triage

1. Check `/health/live` for ASGI process responsiveness.
2. Check `/health/ready` to isolate PostgreSQL/SQLite connectivity vs ML artifact availability (`ml/models/fraud_model.joblib`).
3. Scrape `/metrics` for `finsight_alerts_open` and `finsight_investigations_open` spikes.

## 2. Compromised Token or API Key Response

1. Revoke all active refresh/access sessions for an affected user via `POST /api/v1/auth/logout` with `{"revoke_all": true}`.
2. Revoke compromised institutional keys via `DELETE /api/v1/api-keys/{id}`.
3. Verify audit chain integrity via `GET /api/v1/compliance/audit-chain/verify` to confirm no log tampering occurred.

## 3. Database Backup & Restore (PostgreSQL)

```bash
pg_dump -Fc -U finsight -d finsight > finsight_backup_$(date +%Y%m%d_%H%M).dump
pg_restore -U finsight -d finsight --clean --if-exists finsight_backup.dump
```

After restore, run `GET /api/v1/data-quality/ledger-invariants` and `GET /api/v1/data-quality/report` to confirm FX and ledger conservation invariants pass.
