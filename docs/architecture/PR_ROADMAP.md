# FinSight – 100+ Pull Request Modular Engineering Roadmap

This roadmap organizes the multi-sprint development of **FinSight – Intelligent Financial Analytics** into 105 independently reviewable, test-backed pull requests across 10 engineering domains.

---

## Sprint 1 Foundation & Core Platform (PRs #1 – #10)
1. **PR #001** `feat/repo-foundation-and-scripts` — Repository structure, `.gitignore`, LOC counter, metrics reporter, architecture docs
2. **PR #002** `feat/database-models-and-migrations` — 14 normalized SQLAlchemy models, Alembic migrations, seed data, DB tests
3. **PR #003** `feat/auth-and-audit-core` — JWT authentication, bcrypt hashing, RBAC, immutable audit log service & API
4. **PR #004** `feat/transactions-and-customers` — Customer profiles, transaction processing, CSV import, multi-currency simulated FX
5. **PR #005** `feat/ml-fraud-detection-pipeline` — Synthetic dataset generator, feature engineering, RandomForest & XGBoost training, FastAPI inference
6. **PR #006** `feat/analytics-reconciliation-forecasting` — Dashboard aggregations, expense anomalies, revenue forecasting, payment reconciliation
7. **PR #007** `feat/investigations-alerts-reports` — Suspicious monitoring, investigation workflow, real-time alerts WS, CSV & PDF reports
8. **PR #008** `feat/frontend-core-theme-and-auth` — Next.js TypeScript scaffold, global FinSight theme variables, shell navigation, auth, dashboard
9. **PR #009** `feat/frontend-modules-suite` — All interactive module pages wired to live FastAPI endpoints
10. **PR #010** `feat/e2e-tests-docker-and-docs` — Playwright/integration tests, Docker Compose, full documentation & sprint metrics

## Backend & Core Platform Expansion (PRs #11 – #25)
11. **PR #011** Refresh token rotation and token revocation blacklist table
12. **PR #012** API key authentication for institutional server-to-server ingestion
13. **PR #013** Fine-grained permission matrix middleware per endpoint & resource
14. **PR #014** Rate limiting middleware with sliding-window Redis/in-memory backend
15. **PR #015** Structured JSON request/response correlation-ID logging middleware
16. **PR #016** Idempotency-Key support on transaction creation endpoints
17. **PR #017** Async batch CSV ingestion job queue with progress tracking
18. **PR #018** Transaction webhook dispatcher with HMAC-SHA256 signature verification
19. **PR #019** Configurable fraud rule engine (velocity, geo-mismatch, amount-spike rules)
20. **PR #020** Automated rule-versioning and dry-run rule simulation endpoint
21. **PR #021** Health check probes (`/health/live`, `/health/ready`) with DB & model checks
22. **PR #022** OpenAPI schema enrichment, examples, and error code catalog
23. **PR #023** Pagination cursor support for high-volume transaction feeds
24. **PR #024** Background scheduled reconciliation runner service
25. **PR #025** Export streaming responses for large CSV/JSONL transaction dumps

## Database & Data Engineering (PRs #26 – #40)
26. **PR #026** PostgreSQL composite indexes for `(customer_id, created_at)` and `(status, risk_level)`
27. **PR #027** Monthly transaction table partitioning strategy for PostgreSQL
28. **PR #028** Materialized summary views for executive KPI caching
29. **PR #029** Data quality validation pipeline (schema drift, null spikes, outlier checks)
30. **PR #030** Synthetic data generator enhancements (account takeover & structuring patterns)
31. **PR #031** ETL normalization pipeline from raw payment gateway dumps
32. **PR #032** Double-entry ledger balance invariant validator
33. **PR #033** Archival job for cold transactions older than retention policy
34. **PR #034** PII masking and field-level encryption helpers for sensitive customer fields
35. **PR #035** Multi-currency historical simulated rate snapshot table
36. **PR #036** Read-replica routing helper for heavy analytical queries
37. **PR #037** Database connection pool telemetry and slow-query instrumentation
38. **PR #038** Seed data generator CLI for 100k-row stress benchmarks
39. **PR #039** Alembic downgrade verification suite in CI
40. **PR #040** Backup & restore verification scripts for PostgreSQL

## AI/ML & Fraud Intelligence (PRs #41 – #55)
41. **PR #041** Velocity & rolling-window behavioral features (1h, 24h, 7d spend ratios)
42. **PR #042** Merchant category risk encoding and historical chargeback rate features
43. **PR #043** Time-of-day cyclical encoding and cross-border distance heuristic features
44. **PR #044** LightGBM and Logistic Regression baseline comparison benchmark
45. **PR #045** Hyperparameter tuning pipeline with stratified K-fold cross-validation
46. **PR #046** Probability calibration (Platt scaling / Isotonic regression)
47. **PR #047** SHAP / permutation feature attribution for per-transaction explanations
48. **PR #048** Unsupervised Isolation Forest anomaly detector ensemble
49. **PR #049** Model drift & feature distribution PSI (Population Stability Index) monitor
50. **PR #050** Automated model promotion gate (champion vs challenger evaluation)
51. **PR #051** Cost-sensitive threshold optimizer (minimizing false-positive review cost)
52. **PR #052** SARIMA / Holt-Winters seasonal cash-flow forecasting upgrade
53. **PR #053** Customer segmentation clustering (K-Means spending personas)
54. **PR #054** Graph-based shared-merchant & shared-device ring indicator extraction
55. **PR #055** Batch scoring CLI and REST endpoint for historical backtesting

## Financial Analytics, Reconciliation & Compliance (PRs #56 – #70)
56. **PR #056** Fuzzy matching reconciliation engine (date-window + fee-tolerance matching)
57. **PR #057** Settlement fee discrepancy analyzer for payment processors
58. **PR #058** Automated duplicate payment clustering & resolution workflow
59. **PR #059** Cohort-based customer retention and spend-velocity analytics
60. **PR #060** Budget variance and department expense forecasting module
61. **PR #061** Regulatory SAR (Suspicious Activity Report) structured export template
62. **PR #062** Tamper-evident hash-chained audit log verification endpoint
63. **PR #063** Compliance policy threshold management UI & API
64. **PR #064** Real-time alert deduplication and escalation timer rules
65. **PR #065** Multi-currency FX exposure & simulated sensitivity stress test
66. **PR #066** Scheduled PDF executive briefing generator
67. **PR #067** Investigation SLA tracking & analyst workload balancing metrics
68. **PR #068** Evidence attachment metadata & checksum verification
69. **PR #069** Customer risk tier recalculation trigger on confirmed fraud
70. **PR #070** Chargeback lifecycle tracking & recovery rate analytics

## Frontend & UX Engineering (PRs #71 – #85)
71. **PR #071** Reusable data table component with column sorting, sticky headers, CSV export
72. **PR #072** Interactive transaction inspector drawer with ML explanation breakdown
73. **PR #073** Keyboard shortcuts & command palette for fraud analysts
74. **PR #074** Saved filter presets for transactions & suspicious queues
75. **PR #075** Real-time WebSocket toast notifications & alert bell badge
76. **PR #076** Interactive confusion matrix & ROC/PR curve chart components
77. **PR #077** Customer 360 timeline view with spending sparklines
78. **PR #078** Investigation Kanban / queue board view
79. **PR #079** Reconciliation side-by-side diff viewer
80. **PR #080** Multi-currency switcher & simulated rate disclosure banner
81. **PR #081** Accessible ARIA navigation & keyboard focus audit fixes
82. **PR #082** Responsive mobile drawer & tablet grid optimizations
83. **PR #083** Form validation schemas (Zod) matching backend Pydantic constraints
84. **PR #084** Printable financial report preview layout
85. **PR #085** Frontend performance bundle analysis & route code splitting

## Testing, QA, DevOps & Security (PRs #86 – #105)
86. **PR #086** Comprehensive unit tests for risk scoring edge cases
87. **PR #087** Property-based tests (Hypothesis) for FX & reconciliation math
88. **PR #088** FastAPI integration tests for all RBAC role boundaries
89. **PR #089** WebSocket alert streaming integration tests
90. **PR #090** Load testing suite (Locust) for transaction ingestion throughput
91. **PR #091** Frontend component unit tests (Vitest + React Testing Library)
92. **PR #092** Playwright E2E suite for login, transaction creation, & fraud scoring
93. **PR #093** Playwright E2E suite for investigations, reconciliation, & reports
94. **PR #094** GitHub Actions CI workflow (pytest, ruff, mypy, tsc, next build)
95. **PR #095** Automated Docker multi-stage build & Trivy vulnerability scan
96. **PR #096** Kafka producer/consumer optional streaming ingestion worker
97. **PR #097** Redis caching layer for dashboard KPIs with cache invalidation
98. **PR #098** Prometheus `/metrics` endpoint & Grafana dashboard JSON
99. **PR #099** Security headers middleware (CSP, HSTS, X-Frame-Options)
100. **PR #100** Static analysis & SAST enforcement (`bandit`, `ruff`, `eslint`)
101. **PR #101** OpenAPI TypeScript client codegen sync script
102. **PR #102** Comprehensive API reference & Postman/curl cookbook
103. **PR #103** Production Kubernetes Helm chart templates
104. **PR #104** Disaster recovery & incident response runbook
105. **PR #105** Release v1.0.0 changelog, benchmarks, and architectural review
