# FinSight System Architecture

## 1. Overview
FinSight is a modular financial intelligence, transaction processing, payment reconciliation, forecasting, and AI-powered fraud analytics platform.

```
+-------------------------------------------------------------------+
|                   Next.js + TypeScript Frontend                   |
|   Theme (#0D2746, #F2B705, #F7F3EB, #FFFFFF, #DCE5EF, #172235)   |
|   Recharts | Lucide Icons | Typed REST Client | WebSocket Alerts  |
+---------------------------------+---------------------------------+
                                  | HTTP/REST + WebSocket
+---------------------------------v---------------------------------+
|                      FastAPI Application Core                     |
|  Auth/RBAC (JWT) | Routers | Pydantic Schemas | Audit Middleware  |
+--------+----------------+-----------------+--------------+--------+
         |                |                 |              |
+--------v-------+ +------v-------+ +-------v------+ +-----v--------+
| Transaction &  | |  ML Fraud    | | Analytics &  | | Reporting &  |
| FX Engine      | |  Pipeline    | | Forecasting  | | Alerts (WS)  |
+--------+-------+ +------+-------+ +-------+------+ +-----+--------+
         |                |                 |              |
+--------v----------------v-----------------v--------------v--------+
|                 SQLAlchemy 2.0 ORM + Alembic Layer                |
|        PostgreSQL (Production/Docker) | SQLite (Local Dev)        |
+-------------------------------------------------------------------+
```

## 2. Core Layers
- **Presentation Layer (`frontend/`)**: Next.js App Router with centralized CSS variables (`styles/theme.css`), responsive sidebar navigation, interactive Recharts visualizations, and strict TypeScript models.
- **API & Security Layer (`backend/app/api/`, `backend/app/core/`)**: FastAPI routers, dependency-injected JWT authentication, role-based access control (`admin`, `analyst`, `auditor`, `viewer`), and automatic audit logging.
- **Domain Services (`backend/app/services/`)**: Clean separation of business logic for transactions, fraud scoring, reconciliation, expense anomaly detection, cash-flow forecasting, investigations, alerts, and CSV/PDF reporting.
- **ML Subsystem (`backend/app/ml/`, `ml/`)**: Reproducible synthetic dataset generation, feature engineering, Random Forest and XGBoost training/evaluation, persisted artifacts, and real-time inference with feature-level explanations.
- **Persistence Layer (`backend/app/models/`, `backend/app/database/`)**: 14 normalized tables with primary keys, foreign keys, indexes, and Alembic migration support.

## 3. Data & Disclaimer Policies
- **Synthetic ML Data**: Fraud detection models are trained on realistic synthetic transaction data. Reported precision, recall, F1, ROC-AUC, and confusion matrix metrics reflect synthetic validation splits only and do not represent real-world production banking accuracy.
- **Simulated FX Rates**: Multi-currency normalization uses a clearly labeled static/simulated exchange-rate table (`is_simulated_rate=True`), never presented as live market rates.
- **Forecast Separation**: Revenue and cash-flow predictions are explicitly tagged (`is_forecast=True`) separately from historical actuals.
