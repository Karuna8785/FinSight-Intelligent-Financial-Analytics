import { useMemo, useState } from "react";
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { fraudApi, riskApi } from "../api/endpoints";
import {
  ChartCard,
  DataTable,
  MetricCard,
  Modal,
  PaginationBar,
  StatusBadge,
  Tabs,
} from "../components";
import { useAlertStream } from "../context/AlertStreamContext";
import { useAuth } from "../context/AuthContext";
import { useApiQuery } from "../hooks/useApiQuery";
import { usePagination } from "../hooks/usePagination";
import {
  RISK_LEVELS,
  SUPPORTED_CURRENCIES,
  TRANSACTION_CHANNELS,
  formatCurrency,
  formatDateTime,
  formatPercent,
  titleCase,
} from "../utils/formatters";
import { TransactionDrawer } from "./TransactionDrawer";

export function FraudIntelligencePage() {
  const { token, canWrite } = useAuth();
  const { pushToast } = useAlertStream();
  const [activeTab, setActiveTab] = useState("models");

  const [minScore, setMinScore] = useState(60);
  const [riskLevel, setRiskLevel] = useState("");
  const { page, pageSize, setPage, setPageSize, resetPage } = usePagination(20);
  const [selectedTx, setSelectedTx] = useState(null);

  const [trainOpen, setTrainOpen] = useState(false);
  const [trainSamples, setTrainSamples] = useState(4000);
  const [trainSeed, setTrainSeed] = useState(42);
  const [training, setTraining] = useState(false);

  const [simInput, setSimInput] = useState({
    amount_usd: "8900",
    customer_avg_amount_usd: "650",
    hour_of_day: "2",
    channel: "wire",
    merchant_category: "crypto_exchange",
    country: "NG",
    customer_country: "US",
    customer_risk_tier: "high",
    customer_tx_velocity_24h: "7",
    original_currency: "USD",
    threshold: "0.5",
  });
  const [simResult, setSimResult] = useState(null);
  const [simulating, setSimulating] = useState(false);

  const metricsQuery = useApiQuery(() => fraudApi.modelMetrics(token), [token]);
  const predictionsQuery = useApiQuery(
    () => fraudApi.predictions(token, 100),
    [token],
    { enabled: activeTab === "history" }
  );
  const suspiciousQuery = useApiQuery(
    () =>
      riskApi.suspicious(token, {
        min_score: minScore,
        risk_level: riskLevel,
        page,
        page_size: pageSize,
      }),
    [token, minScore, riskLevel, page, pageSize],
    { enabled: activeTab === "queue" }
  );

  const metrics = metricsQuery.data;

  const featureImportanceChart = useMemo(() => {
    if (!metrics?.feature_importance) return [];
    return Object.entries(metrics.feature_importance)
      .map(([feature, importance]) => ({
        feature: titleCase(feature),
        importance: Number((importance * 100).toFixed(2)),
      }))
      .sort((a, b) => b.importance - a.importance)
      .slice(0, 10);
  }, [metrics]);

  async function handleRetrain(event) {
    event.preventDefault();
    setTraining(true);
    try {
      const updated = await fraudApi.train(token, {
        samples: Number(trainSamples),
        seed: Number(trainSeed),
      });
      metricsQuery.setData(updated);
      setTrainOpen(false);
      pushToast({
        title: "Model training complete",
        message: `Promoted ${updated.algorithm} (${updated.version_tag}) with ROC-AUC ${updated.roc_auc.toFixed(3)}.`,
        tone: "green",
      });
    } catch (err) {
      pushToast({ title: "Training failed", message: err.message, tone: "red" });
    } finally {
      setTraining(false);
    }
  }

  async function handleSimulate(event) {
    event.preventDefault();
    setSimulating(true);
    try {
      const res = await fraudApi.predictAdhoc(token, {
        amount_usd: Number(simInput.amount_usd),
        customer_avg_amount_usd: Number(simInput.customer_avg_amount_usd),
        hour_of_day: Number(simInput.hour_of_day),
        channel: simInput.channel,
        merchant_category: simInput.merchant_category,
        country: simInput.country.toUpperCase(),
        customer_country: simInput.customer_country.toUpperCase(),
        customer_risk_tier: simInput.customer_risk_tier,
        customer_tx_velocity_24h: Number(simInput.customer_tx_velocity_24h),
        original_currency: simInput.original_currency,
        threshold: Number(simInput.threshold),
      });
      setSimResult(res);
    } catch (err) {
      pushToast({ title: "Simulation failed", message: err.message, tone: "red" });
    } finally {
      setSimulating(false);
    }
  }

  const cm = metrics?.confusion_matrix || [
    [0, 0],
    [0, 0],
  ];

  return (
    <div className="fs-page">
      <header className="page-header">
        <div>
          <span className="eyebrow">AI/ML Risk Engine &amp; Monitoring</span>
          <h1>Fraud Intelligence Studio</h1>
        </div>
        <div className="fs-header-actions">
          {canWrite && (
            <button type="button" className="fs-btn fs-btn--primary" onClick={() => setTrainOpen(true)}>
              Retrain Fraud Models
            </button>
          )}
        </div>
      </header>

      <Tabs
        activeTab={activeTab}
        onChange={setActiveTab}
        tabs={[
          { id: "models", label: "Model Metrics & Evaluation" },
          { id: "queue", label: "Suspicious Queue", badge: suspiciousQuery.data?.meta?.total ?? null },
          { id: "simulator", label: "What-If Fraud Simulator" },
          { id: "history", label: "Prediction History" },
        ]}
      />

      {activeTab === "models" && (
        <div className="fs-stack">
          {metrics?.disclaimer && (
            <div className="fs-info-banner">
              <strong>Synthetic Training Notice:</strong> {metrics.disclaimer}
            </div>
          )}

          <section className="metrics-grid">
            <MetricCard
              label="Active Classifier"
              value={metrics?.algorithm || "-"}
              subtitle={`Version ${metrics?.version_tag || "-"}`}
              tone="blue"
              icon="fraud"
            />
            <MetricCard
              label="ROC-AUC Score"
              value={metrics ? metrics.roc_auc.toFixed(4) : "-"}
              subtitle={`${metrics?.training_samples || 0} train / ${metrics?.test_samples || 0} test`}
              tone="green"
              icon="analytics"
            />
            <MetricCard
              label="F1 Score"
              value={metrics ? metrics.f1_score.toFixed(4) : "-"}
              subtitle={`Precision ${metrics ? formatPercent(metrics.precision, 1) : "-"}`}
              tone="yellow"
              icon="analytics"
            />
            <MetricCard
              label="Recall"
              value={metrics ? formatPercent(metrics.recall, 1) : "-"}
              subtitle={`Synthetic fraud rate ${metrics?.fraud_rate_pct ?? 0}%`}
              tone="red"
              icon="fraud"
            />
          </section>

          <section className="fs-two-col-grid">
            <ChartCard
              eyebrow="Explainability"
              title="Top Feature Importance (%)"
              subtitle={metrics?.algorithm || ""}
              height={280}
            >
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={featureImportanceChart} layout="vertical" margin={{ left: 30 }}>
                  <CartesianGrid strokeDasharray="3 3" horizontal={false} />
                  <XAxis type="number" tickFormatter={(v) => `${v}%`} tick={{ fontSize: 11 }} />
                  <YAxis type="category" dataKey="feature" width={135} tick={{ fontSize: 11 }} />
                  <Tooltip formatter={(v) => `${v}%`} />
                  <Bar dataKey="importance" name="Importance %" fill="#0D2746" radius={[0, 5, 5, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </ChartCard>

            <article className="panel fs-chart-card">
              <div className="panel-header">
                <div>
                  <span>Evaluation matrix</span>
                  <h3>Confusion Matrix &amp; Model Comparison</h3>
                </div>
              </div>
              <div className="fs-cm-grid">
                <div className="fs-cm-cell fs-cm-cell--tn">
                  <span>True Negative</span>
                  <strong>{cm[0]?.[0] ?? 0}</strong>
                </div>
                <div className="fs-cm-cell fs-cm-cell--fp">
                  <span>False Positive</span>
                  <strong>{cm[0]?.[1] ?? 0}</strong>
                </div>
                <div className="fs-cm-cell fs-cm-cell--fn">
                  <span>False Negative</span>
                  <strong>{cm[1]?.[0] ?? 0}</strong>
                </div>
                <div className="fs-cm-cell fs-cm-cell--tp">
                  <span>True Positive</span>
                  <strong>{cm[1]?.[1] ?? 0}</strong>
                </div>
              </div>
              <div style={{ marginTop: 14 }}>
                <DataTable
                  rows={metrics?.comparison || []}
                  columns={[
                    { key: "algorithm", label: "Algorithm" },
                    { key: "roc_auc", label: "ROC-AUC", align: "right", render: (r) => r.roc_auc.toFixed(4) },
                    { key: "f1_score", label: "F1", align: "right", render: (r) => r.f1_score.toFixed(4) },
                    { key: "precision", label: "Precision", align: "right", render: (r) => formatPercent(r.precision, 1) },
                    { key: "recall", label: "Recall", align: "right", render: (r) => formatPercent(r.recall, 1) },
                  ]}
                />
              </div>
            </article>
          </section>
        </div>
      )}

      {activeTab === "queue" && (
        <section className="panel recent">
          <div className="fs-filterbar">
            <label className="fs-filter-select" style={{ minWidth: 220 }}>
              <span>Minimum Risk Score: {minScore}</span>
              <input
                type="range"
                min={0}
                max={95}
                step={5}
                value={minScore}
                onChange={(e) => {
                  setMinScore(Number(e.target.value));
                  resetPage();
                }}
              />
            </label>
            <label className="fs-filter-select">
              <span>Risk Level</span>
              <select
                value={riskLevel}
                onChange={(e) => {
                  setRiskLevel(e.target.value);
                  resetPage();
                }}
              >
                <option value="">All levels</option>
                {RISK_LEVELS.map((lvl) => (
                  <option key={lvl} value={lvl}>
                    {titleCase(lvl)}
                  </option>
                ))}
              </select>
            </label>
          </div>

          <DataTable
            loading={suspiciousQuery.loading}
            rows={suspiciousQuery.data?.items || []}
            exportFilename="finsight-suspicious-queue.csv"
            onRowClick={(tx) => setSelectedTx(tx)}
            columns={[
              { key: "transaction_ref", label: "Reference" },
              { key: "customer_name", label: "Customer" },
              { key: "merchant_name", label: "Merchant" },
              {
                key: "amount_usd",
                label: "Amount (USD)",
                align: "right",
                render: (r) => formatCurrency(r.amount_usd, "USD", 2),
              },
              {
                key: "risk_score",
                label: "Score",
                align: "right",
                rawValue: (r) => r.risk_score?.numeric_score ?? 0,
                render: (r) => (r.risk_score ? r.risk_score.numeric_score.toFixed(1) : "-"),
              },
              {
                key: "risk_level",
                label: "Tier",
                render: (r) => <StatusBadge value={r.risk_score?.risk_level || "pending"} />,
              },
              { key: "status", label: "Status", render: (r) => <StatusBadge value={r.status} /> },
            ]}
          />

          <PaginationBar
            meta={suspiciousQuery.data?.meta}
            page={page}
            pageSize={pageSize}
            onPageChange={setPage}
            onPageSizeChange={setPageSize}
          />
        </section>
      )}

      {activeTab === "simulator" && (
        <section className="fs-two-col-grid">
          <article className="panel recent">
            <div className="panel-header" style={{ marginBottom: 14 }}>
              <div>
                <span>Interactive inference</span>
                <h3>What-If Transaction Payload</h3>
              </div>
            </div>
            <form className="fs-form-grid" onSubmit={handleSimulate}>
              <label className="fs-form-field">
                Amount (USD)
                <input
                  type="number"
                  step="0.01"
                  value={simInput.amount_usd}
                  onChange={(e) => setSimInput({ ...simInput, amount_usd: e.target.value })}
                />
              </label>
              <label className="fs-form-field">
                Customer Avg Spend (USD)
                <input
                  type="number"
                  step="0.01"
                  value={simInput.customer_avg_amount_usd}
                  onChange={(e) =>
                    setSimInput({ ...simInput, customer_avg_amount_usd: e.target.value })
                  }
                />
              </label>
              <label className="fs-form-field">
                Channel
                <select
                  value={simInput.channel}
                  onChange={(e) => setSimInput({ ...simInput, channel: e.target.value })}
                >
                  {TRANSACTION_CHANNELS.map((c) => (
                    <option key={c} value={c}>
                      {titleCase(c)}
                    </option>
                  ))}
                </select>
              </label>
              <label className="fs-form-field">
                Merchant Category
                <input
                  value={simInput.merchant_category}
                  onChange={(e) => setSimInput({ ...simInput, merchant_category: e.target.value })}
                />
              </label>
              <label className="fs-form-field">
                Tx Country
                <input
                  value={simInput.country}
                  onChange={(e) => setSimInput({ ...simInput, country: e.target.value })}
                />
              </label>
              <label className="fs-form-field">
                Customer Home Country
                <input
                  value={simInput.customer_country}
                  onChange={(e) => setSimInput({ ...simInput, customer_country: e.target.value })}
                />
              </label>
              <label className="fs-form-field">
                Hour of Day (0-23)
                <input
                  type="number"
                  min={0}
                  max={23}
                  value={simInput.hour_of_day}
                  onChange={(e) => setSimInput({ ...simInput, hour_of_day: e.target.value })}
                />
              </label>
              <label className="fs-form-field">
                24h Tx Velocity
                <input
                  type="number"
                  min={0}
                  max={500}
                  value={simInput.customer_tx_velocity_24h}
                  onChange={(e) =>
                    setSimInput({ ...simInput, customer_tx_velocity_24h: e.target.value })
                  }
                />
              </label>
              <label className="fs-form-field">
                Customer Risk Tier
                <select
                  value={simInput.customer_risk_tier}
                  onChange={(e) => setSimInput({ ...simInput, customer_risk_tier: e.target.value })}
                >
                  <option value="low">Low</option>
                  <option value="medium">Medium</option>
                  <option value="high">High</option>
                </select>
              </label>
              <label className="fs-form-field">
                Currency
                <select
                  value={simInput.original_currency}
                  onChange={(e) => setSimInput({ ...simInput, original_currency: e.target.value })}
                >
                  {SUPPORTED_CURRENCIES.map((c) => (
                    <option key={c} value={c}>
                      {c}
                    </option>
                  ))}
                </select>
              </label>
              <label className="fs-form-field fs-form-field--full">
                Decision Threshold: {simInput.threshold}
                <input
                  type="range"
                  min={0.05}
                  max={0.95}
                  step={0.05}
                  value={simInput.threshold}
                  onChange={(e) => setSimInput({ ...simInput, threshold: e.target.value })}
                />
              </label>
              <div className="fs-form-field--full">
                <button type="submit" className="fs-btn fs-btn--primary" disabled={simulating}>
                  {simulating ? "Scoring..." : "Score Simulated Transaction"}
                </button>
              </div>
            </form>
          </article>

          <article className="panel recent">
            <div className="panel-header" style={{ marginBottom: 14 }}>
              <div>
                <span>Inference output</span>
                <h3>Prediction &amp; Top Drivers</h3>
              </div>
              {simResult && <StatusBadge value={simResult.risk_level} />}
            </div>
            {!simResult ? (
              <p className="fs-muted">
                Submit a scenario on the left to inspect real-time fraud probability and feature drivers.
              </p>
            ) : (
              <div className="fs-stack">
                <div className="fs-kv-grid">
                  <div>
                    <span>Fraud Probability</span>
                    <strong>{formatPercent(simResult.fraud_probability, 2)}</strong>
                  </div>
                  <div>
                    <span>Risk Score (0-100)</span>
                    <strong>{simResult.risk_score.toFixed(1)}</strong>
                  </div>
                  <div>
                    <span>Predicted Class</span>
                    <strong>{titleCase(simResult.predicted_label)}</strong>
                  </div>
                  <div>
                    <span>Model Version</span>
                    <strong>
                      {simResult.algorithm} ({simResult.model_version_tag})
                    </strong>
                  </div>
                </div>
                <DataTable
                  rows={simResult.top_drivers || []}
                  columns={[
                    { key: "label", label: "Driver" },
                    { key: "value", label: "Value", align: "right" },
                    { key: "importance", label: "Importance", align: "right", render: (r) => r.importance.toFixed(3) },
                    { key: "impact_score", label: "Impact", align: "right", render: (r) => r.impact_score.toFixed(3) },
                  ]}
                />
              </div>
            )}
          </article>
        </section>
      )}

      {activeTab === "history" && (
        <section className="panel recent">
          <DataTable
            loading={predictionsQuery.loading}
            rows={predictionsQuery.data || []}
            exportFilename="finsight-fraud-predictions.csv"
            columns={[
              { key: "transaction_id", label: "Tx ID" },
              { key: "model_version_tag", label: "Model" },
              {
                key: "fraud_probability",
                label: "Probability",
                align: "right",
                render: (r) => formatPercent(r.fraud_probability, 2),
              },
              {
                key: "predicted_label",
                label: "Label",
                render: (r) => <StatusBadge value={r.predicted_label === "fraud" ? "flagged" : "completed"} label={titleCase(r.predicted_label)} />,
              },
              { key: "threshold_used", label: "Threshold", align: "right" },
              {
                key: "predicted_at",
                label: "Scored At",
                render: (r) => formatDateTime(r.predicted_at),
              },
            ]}
          />
        </section>
      )}

      <Modal
        open={trainOpen}
        onClose={() => setTrainOpen(false)}
        title="Retrain Fraud Detection Models"
        subtitle="Random Forest & XGBoost synthetic benchmark"
      >
        <form id="retrain-form" className="fs-form-grid" onSubmit={handleRetrain}>
          <label className="fs-form-field">
            Synthetic Samples (500 - 50,000)
            <input
              type="number"
              min={500}
              max={50000}
              value={trainSamples}
              onChange={(e) => setTrainSamples(e.target.value)}
            />
          </label>
          <label className="fs-form-field">
            Random Seed
            <input
              type="number"
              min={1}
              max={99999}
              value={trainSeed}
              onChange={(e) => setTrainSeed(e.target.value)}
            />
          </label>
        </form>
        <div className="fs-modal__footer" style={{ paddingInline: 0, paddingBottom: 0, marginTop: 16 }}>
          <button type="button" className="fs-btn fs-btn--ghost" onClick={() => setTrainOpen(false)}>
            Cancel
          </button>
          <button type="submit" form="retrain-form" className="fs-btn fs-btn--primary" disabled={training}>
            {training ? "Training models..." : "Start Training"}
          </button>
        </div>
      </Modal>

      <TransactionDrawer
        transaction={selectedTx}
        open={Boolean(selectedTx)}
        onClose={() => setSelectedTx(null)}
        onUpdated={() => {
          suspiciousQuery.refetch({ silent: true });
          setSelectedTx(null);
        }}
      />
    </div>
  );
}
