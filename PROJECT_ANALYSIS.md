# Project Analysis

## Repository Baseline

FinSight is a Python/FastAPI financial analytics platform with an SQLAlchemy ORM,
Alembic migrations, synthetic ML fraud training, FastAPI tests, and repository
metrics utilities. The baseline contained no frontend source directory.

## Inspected Areas

- Backend application, models, schemas, services, API routers, database, and tests.
- Machine-learning generator, training pipeline, evaluation artifacts, and inference.
- Git history and all 6 existing feature PRs.
- GitHub branch and PR state through the authenticated GitHub CLI.
- LOC, configuration, documentation, and test inventory.

## Baseline Metrics

- Source code LOC: 5,347.
- Backend LOC: 4,725.
- ML LOC: 267.
- Script LOC: 355.
- Test LOC: 436.
- Existing commits: 11 at initial inspection.
- Existing merged pull requests: 6.
- Existing branches: `main` plus remote `main`.
- Baseline tests: 19 passed.

## Inspection Findings

- Core authentication, RBAC, audit, customer, transaction, FX, fraud, analytics,
  reconciliation, forecasting, and reporting models are implemented.
- Investigation and alert ORM models exist but had no functional API/service layer.
- Financial report metadata existed but had no generation workflow.
- No Next.js frontend, Docker configuration, CI workflow, or Playwright suite was present.
