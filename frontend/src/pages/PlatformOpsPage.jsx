import { useState } from "react";
import {
  apiKeysApi,
  fraudApi,
  platformOpsApi,
  rulesApi,
  webhooksApi,
} from "../api/endpoints";
import {
  DataTable,
  JsonViewer,
  MetricCard,
  Modal,
  StatusBadge,
  Tabs,
} from "../components";
import { useAlertStream } from "../context/AlertStreamContext";
import { useAuth } from "../context/AuthContext";
import { useApiQuery } from "../hooks/useApiQuery";
import { formatCurrency, formatDateTime, titleCase } from "../utils/formatters";

export function PlatformOpsPage() {
  const { token, canWrite, canAudit } = useAuth();
  const { pushToast } = useAlertStream();
  const [activeTab, setActiveTab] = useState("rules");

  const [ruleModalOpen, setRuleModalOpen] = useState(false);
  const [ruleForm, setRuleForm] = useState({
    rule_code: "HIGH_VALUE_ALERT",
    name: "High Value Wire Rule",
    rule_type: "amount_threshold",
    threshold_value: "5000",
    weight_points: "35",
  });
  const [simResult, setSimResult] = useState(null);

  const [webhookModalOpen, setWebhookModalOpen] = useState(false);
  const [webhookForm, setWebhookForm] = useState({
    name: "Risk SIEM Receiver",
    target_url: "https://hooks.example.internal/finsight",
  });
  const [createdSecret, setCreatedSecret] = useState("");

  const [keyModalOpen, setKeyModalOpen] = useState(false);
  const [keyName, setKeyName] = useState("Gateway Ingestion Service");
  const [rawApiKey, setRawApiKey] = useState("");

  const rulesQuery = useApiQuery(() => rulesApi.list(token), [token]);
  const webhooksQuery = useApiQuery(
    () => webhooksApi.list(token),
    [token],
    { enabled: activeTab === "webhooks" }
  );
  const keysQuery = useApiQuery(
    () => apiKeysApi.list(token),
    [token],
    { enabled: activeTab === "apikeys" && canWrite }
  );
  const dqQuery = useApiQuery(
    () => platformOpsApi.dataQualityReport(token),
    [token],
    { enabled: activeTab === "health" && (canWrite || canAudit) }
  );
  const ledgerQuery = useApiQuery(
    () => platformOpsApi.ledgerInvariants(token),
    [token],
    { enabled: activeTab === "health" && (canWrite || canAudit) }
  );
  const driftQuery = useApiQuery(
    () => fraudApi.driftMonitor(token),
    [token],
    { enabled: activeTab === "mlops" }
  );
  const segmentsQuery = useApiQuery(
    () => fraudApi.customerSegments(token, 4),
    [token],
    { enabled: activeTab === "mlops" }
  );
  const chargebackQuery = useApiQuery(
    () => platformOpsApi.listChargebacks(token),
    [token],
    { enabled: activeTab === "chargebacks" }
  );
  const chargebackStatsQuery = useApiQuery(
    () => platformOpsApi.chargebackAnalytics(token),
    [token],
    { enabled: activeTab === "chargebacks" }
  );

  async function handleCreateRule(event) {
    event.preventDefault();
    try {
      await rulesApi.create(token, {
        rule_code: ruleForm.rule_code.trim().toUpperCase(),
        name: ruleForm.name.trim(),
        rule_type: ruleForm.rule_type,
        threshold_value: Number(ruleForm.threshold_value),
        weight_points: Number(ruleForm.weight_points),
      });
      setRuleModalOpen(false);
      rulesQuery.refetch({ silent: true });
      pushToast({ title: "Fraud rule created", message: ruleForm.rule_code, tone: "green" });
    } catch (err) {
      pushToast({ title: "Rule creation failed", message: err.message, tone: "red" });
    }
  }

  async function handleDryRunRules() {
    try {
      const res = await rulesApi.simulate(token, {
        amount_usd: 7500,
        tx_count_24h: 6,
        country: "GB",
        customer_country: "US",
        channel: "wire",
        hour_of_day: 2,
      });
      setSimResult(res);
    } catch (err) {
      pushToast({ title: "Simulation failed", message: err.message, tone: "red" });
    }
  }

  async function handleCreateWebhook(event) {
    event.preventDefault();
    try {
      const created = await webhooksApi.create(token, {
        name: webhookForm.name.trim(),
        target_url: webhookForm.target_url.trim(),
        event_types: ["transaction.flagged", "alert.created"],
      });
      setCreatedSecret(created.secret);
      setWebhookModalOpen(false);
      webhooksQuery.refetch({ silent: true });
      pushToast({ title: "Webhook registered", message: created.name, tone: "green" });
    } catch (err) {
      pushToast({ title: "Webhook failed", message: err.message, tone: "red" });
    }
  }

  async function handleCreateApiKey(event) {
    event.preventDefault();
    try {
      const created = await apiKeysApi.create(token, {
        name: keyName.trim(),
        scopes: ["transactions:read", "transactions:write"],
        expires_in_days: 90,
      });
      setRawApiKey(created.raw_api_key);
      setKeyModalOpen(false);
      keysQuery.refetch({ silent: true });
      pushToast({ title: "API key issued", message: created.key_prefix, tone: "green" });
    } catch (err) {
      pushToast({ title: "API key creation failed", message: err.message, tone: "red" });
    }
  }

  return (
    <div className="fs-page">
      <header className="page-header">
        <div>
          <span className="eyebrow">Rules engine, ML Ops, Webhooks &amp; Data Quality</span>
          <h1>Platform Operations Studio</h1>
        </div>
        <div className="fs-header-actions">
          {canWrite && activeTab === "rules" && (
            <>
              <button type="button" className="fs-btn fs-btn--ghost" onClick={handleDryRunRules}>
                Dry-Run Rules
              </button>
              <button type="button" className="fs-btn fs-btn--primary" onClick={() => setRuleModalOpen(true)}>
                + New Fraud Rule
              </button>
            </>
          )}
          {canWrite && activeTab === "webhooks" && (
            <button type="button" className="fs-btn fs-btn--primary" onClick={() => setWebhookModalOpen(true)}>
              + Register Webhook
            </button>
          )}
          {canWrite && activeTab === "apikeys" && (
            <button type="button" className="fs-btn fs-btn--primary" onClick={() => setKeyModalOpen(true)}>
              + Issue API Key
            </button>
          )}
        </div>
      </header>

      <Tabs
        activeTab={activeTab}
        onChange={setActiveTab}
        tabs={[
          { id: "rules", label: "Fraud Rules Engine", badge: rulesQuery.data?.length ?? 0 },
          { id: "mlops", label: "Drift & Personas (MLOps)" },
          { id: "webhooks", label: "HMAC Webhooks" },
          ...(canWrite ? [{ id: "apikeys", label: "API Keys" }] : []),
          { id: "health", label: "Data Quality & Ledger" },
          { id: "chargebacks", label: "Chargebacks" },
        ]}
      />

      {activeTab === "rules" && (
        <div className="fs-stack">
          <section className="panel recent">
            <DataTable
              loading={rulesQuery.loading}
              rows={rulesQuery.data || []}
              columns={[
                { key: "rule_code", label: "Code" },
                { key: "name", label: "Name" },
                { key: "rule_type", label: "Type", render: (r) => titleCase(r.rule_type) },
                { key: "threshold_value", label: "Threshold", align: "right" },
                { key: "weight_points", label: "Weight", align: "right" },
                { key: "version", label: "Version", align: "right", render: (r) => `v${r.version}` },
                {
                  key: "is_active",
                  label: "Status",
                  render: (r) => <StatusBadge value={r.is_active ? "active" : "closed"} label={r.is_active ? "Active" : "Paused"} />,
                },
              ]}
            />
          </section>
          {simResult && <JsonViewer title="Dry-Run Rule Simulation Output ($7,500 cross-border wire)" data={simResult} />}
        </div>
      )}

      {activeTab === "mlops" && (
        <div className="fs-stack">
          <section className="metrics-grid">
            <MetricCard
              label="Feature Drift Status"
              value={titleCase(driftQuery.data?.overall_status || "stable")}
              subtitle={`Window: ${driftQuery.data?.baseline_window_size ?? 0} vs ${driftQuery.data?.recent_window_size ?? 0}`}
              tone={driftQuery.data?.overall_status === "significant_drift" ? "red" : "green"}
              icon="analytics"
            />
            <MetricCard
              label="Amount PSI"
              value={driftQuery.data?.features?.amount_usd?.psi ?? 0}
              subtitle={titleCase(driftQuery.data?.features?.amount_usd?.status || "stable")}
              tone="blue"
              icon="analytics"
            />
            <MetricCard
              label="Segmented Customers"
              value={segmentsQuery.data?.customer_count ?? 0}
              subtitle="K-Means behavioral clustering"
              tone="yellow"
              icon="customers"
            />
            <MetricCard
              label="Personas Active"
              value={Object.keys(segmentsQuery.data?.persona_summary || {}).length}
              subtitle="Spending cohorts"
              tone="green"
              icon="customers"
            />
          </section>
          <section className="panel recent">
            <DataTable
              loading={segmentsQuery.loading}
              rows={segmentsQuery.data?.customers || []}
              exportFilename="finsight-customer-segments.csv"
              columns={[
                { key: "customer_code", label: "Code" },
                { key: "full_name", label: "Customer" },
                { key: "persona", label: "K-Means Persona", render: (r) => <StatusBadge value="info" label={r.persona} /> },
                { key: "tx_count", label: "Tx Count", align: "right" },
                {
                  key: "total_spend_usd",
                  label: "Total Spend",
                  align: "right",
                  render: (r) => formatCurrency(r.total_spend_usd, "USD", 2),
                },
                {
                  key: "avg_ticket_usd",
                  label: "Avg Ticket",
                  align: "right",
                  render: (r) => formatCurrency(r.avg_ticket_usd, "USD", 2),
                },
              ]}
            />
          </section>
        </div>
      )}

      {activeTab === "webhooks" && (
        <div className="fs-stack">
          {createdSecret && (
            <div className="fs-info-banner">
              <strong>Copy HMAC Signing Secret (shown once):</strong> <code>{createdSecret}</code>
            </div>
          )}
          <section className="panel recent">
            <DataTable
              loading={webhooksQuery.loading}
              rows={webhooksQuery.data || []}
              columns={[
                { key: "id", label: "ID" },
                { key: "name", label: "Subscription" },
                { key: "target_url", label: "Target URL" },
                {
                  key: "event_types_json",
                  label: "Events",
                  render: (r) => (r.event_types_json || []).join(", "),
                },
                { key: "created_at", label: "Created", render: (r) => formatDateTime(r.created_at) },
              ]}
            />
          </section>
        </div>
      )}

      {activeTab === "apikeys" && canWrite && (
        <div className="fs-stack">
          {rawApiKey && (
            <div className="fs-info-banner">
              <strong>Copy Institutional API Key (shown once):</strong> <code>{rawApiKey}</code>
            </div>
          )}
          <section className="panel recent">
            <DataTable
              loading={keysQuery.loading}
              rows={keysQuery.data || []}
              columns={[
                { key: "id", label: "ID" },
                { key: "name", label: "Key Name" },
                { key: "key_prefix", label: "Prefix" },
                { key: "scopes_json", label: "Scopes", render: (r) => (r.scopes_json || []).join(", ") },
                {
                  key: "is_active",
                  label: "Status",
                  render: (r) => <StatusBadge value={r.is_active ? "active" : "flagged"} label={r.is_active ? "Active" : "Revoked"} />,
                },
                { key: "created_at", label: "Created", render: (r) => formatDateTime(r.created_at) },
              ]}
            />
          </section>
        </div>
      )}

      {activeTab === "health" && (
        <div className="fs-stack">
          <section className="metrics-grid">
            <MetricCard
              label="Data Quality"
              value={titleCase(dqQuery.data?.overall_status || "healthy")}
              subtitle={`${dqQuery.data?.total_transactions_scanned ?? 0} tx scanned`}
              tone={dqQuery.data?.overall_status === "healthy" ? "green" : "red"}
              icon="audit"
            />
            <MetricCard
              label="Ledger Invariant"
              value={titleCase(ledgerQuery.data?.invariant_status || "valid")}
              subtitle={`${ledgerQuery.data?.fx_conversion_imbalances ?? 0} FX imbalances`}
              tone={ledgerQuery.data?.invariant_status === "valid" ? "green" : "red"}
              icon="reconciliation"
            />
            <MetricCard
              label="Settled Net Flow"
              value={formatCurrency(ledgerQuery.data?.net_settled_flow_usd ?? 0)}
              tone="blue"
              icon="analytics"
            />
            <MetricCard
              label="IQR Amount Outliers"
              value={dqQuery.data?.extreme_amount_outliers ?? 0}
              tone="yellow"
              icon="fraud"
            />
          </section>
          <section className="panel recent">
            <DataTable
              loading={dqQuery.loading}
              rows={dqQuery.data?.checks || []}
              columns={[
                { key: "check", label: "Quality Check", render: (r) => titleCase(r.check) },
                {
                  key: "status",
                  label: "Result",
                  render: (r) => <StatusBadge value={r.status === "pass" ? "completed" : "flagged"} label={titleCase(r.status)} />,
                },
                { key: "violations", label: "Violations", align: "right" },
              ]}
            />
          </section>
        </div>
      )}

      {activeTab === "chargebacks" && (
        <div className="fs-stack">
          <section className="metrics-grid">
            <MetricCard
              label="Total Cases"
              value={chargebackStatsQuery.data?.total_cases ?? 0}
              tone="blue"
              icon="investigations"
            />
            <MetricCard
              label="Disputed Volume"
              value={formatCurrency(chargebackStatsQuery.data?.total_disputed_usd ?? 0)}
              tone="red"
              icon="fraud"
            />
            <MetricCard
              label="Recovered Funds"
              value={formatCurrency(chargebackStatsQuery.data?.total_recovered_usd ?? 0)}
              tone="green"
              icon="reconciliation"
            />
            <MetricCard
              label="Recovery Rate"
              value={`${chargebackStatsQuery.data?.recovery_rate_pct ?? 0}%`}
              tone="yellow"
              icon="analytics"
            />
          </section>
          <section className="panel recent">
            <DataTable
              loading={chargebackQuery.loading}
              rows={chargebackQuery.data || []}
              columns={[
                { key: "chargeback_code", label: "Code" },
                { key: "transaction_id", label: "Tx ID", align: "right" },
                { key: "reason_code", label: "Reason", render: (r) => titleCase(r.reason_code) },
                {
                  key: "disputed_amount_usd",
                  label: "Disputed",
                  align: "right",
                  render: (r) => formatCurrency(r.disputed_amount_usd, "USD", 2),
                },
                {
                  key: "recovered_amount_usd",
                  label: "Recovered",
                  align: "right",
                  render: (r) => formatCurrency(r.recovered_amount_usd, "USD", 2),
                },
                { key: "status", label: "Status", render: (r) => <StatusBadge value={r.status} /> },
              ]}
            />
          </section>
        </div>
      )}

      <Modal open={ruleModalOpen} onClose={() => setRuleModalOpen(false)} title="Create Fraud Engine Rule">
        <form id="rule-form" className="fs-form-grid" onSubmit={handleCreateRule}>
          <label className="fs-form-field">
            Rule Code (UPPER_SNAKE)
            <input value={ruleForm.rule_code} onChange={(e) => setRuleForm({ ...ruleForm, rule_code: e.target.value })} />
          </label>
          <label className="fs-form-field">
            Name
            <input value={ruleForm.name} onChange={(e) => setRuleForm({ ...ruleForm, name: e.target.value })} />
          </label>
          <label className="fs-form-field">
            Rule Type
            <select value={ruleForm.rule_type} onChange={(e) => setRuleForm({ ...ruleForm, rule_type: e.target.value })}>
              <option value="amount_threshold">Amount Threshold</option>
              <option value="velocity_24h">24h Velocity</option>
              <option value="geo_mismatch">Geo Mismatch</option>
              <option value="high_risk_channel">High-Risk Channel</option>
              <option value="off_hours">Off-Hours Window</option>
            </select>
          </label>
          <label className="fs-form-field">
            Threshold Value
            <input type="number" value={ruleForm.threshold_value} onChange={(e) => setRuleForm({ ...ruleForm, threshold_value: e.target.value })} />
          </label>
          <label className="fs-form-field fs-form-field--full">
            Weight Points (1-100)
            <input type="number" value={ruleForm.weight_points} onChange={(e) => setRuleForm({ ...ruleForm, weight_points: e.target.value })} />
          </label>
        </form>
        <div className="fs-modal__footer" style={{ paddingInline: 0, paddingBottom: 0, marginTop: 16 }}>
          <button type="button" className="fs-btn fs-btn--ghost" onClick={() => setRuleModalOpen(false)}>Cancel</button>
          <button type="submit" form="rule-form" className="fs-btn fs-btn--primary">Save Rule</button>
        </div>
      </Modal>

      <Modal open={webhookModalOpen} onClose={() => setWebhookModalOpen(false)} title="Register Outbound Webhook">
        <form id="webhook-form" className="fs-stack" onSubmit={handleCreateWebhook}>
          <label className="fs-form-field">
            Subscription Name
            <input value={webhookForm.name} onChange={(e) => setWebhookForm({ ...webhookForm, name: e.target.value })} />
          </label>
          <label className="fs-form-field">
            Target HTTPS URL
            <input value={webhookForm.target_url} onChange={(e) => setWebhookForm({ ...webhookForm, target_url: e.target.value })} />
          </label>
          <button type="submit" className="fs-btn fs-btn--primary">Create Webhook</button>
        </form>
      </Modal>

      <Modal open={keyModalOpen} onClose={() => setKeyModalOpen(false)} title="Issue Scoped Institutional API Key">
        <form id="key-form" className="fs-stack" onSubmit={handleCreateApiKey}>
          <label className="fs-form-field">
            Key Name
            <input value={keyName} onChange={(e) => setKeyName(e.target.value)} />
          </label>
          <button type="submit" className="fs-btn fs-btn--primary">Generate Key</button>
        </form>
      </Modal>
    </div>
  );
}
