import { useMemo, useState } from "react";
import { reconciliationApi } from "../api/endpoints";
import {
  DataTable,
  FilterBar,
  MetricCard,
  Modal,
  StatusBadge,
  Tabs,
} from "../components";
import { useAlertStream } from "../context/AlertStreamContext";
import { useAuth } from "../context/AuthContext";
import { useApiQuery } from "../hooks/useApiQuery";
import {
  SUPPORTED_CURRENCIES,
  formatCurrency,
  formatDateTime,
  titleCase,
} from "../utils/formatters";
import { hasValidationErrors, validatePaymentRecordCreate } from "../utils/validators";

export function ReconciliationPage() {
  const { token, canWrite } = useAuth();
  const { pushToast } = useAlertStream();
  const [activeTab, setActiveTab] = useState("items");
  const [statusFilter, setStatusFilter] = useState("");
  const [search, setSearch] = useState("");
  const [running, setRunning] = useState(false);

  const [addOpen, setAddOpen] = useState(false);
  const [saving, setSaving] = useState(false);
  const [formErrors, setFormErrors] = useState({});
  const [formValues, setFormValues] = useState({
    external_payment_id: "",
    transaction_ref: "",
    gateway_name: "Stripe-Sim",
    amount_usd: "",
    currency: "USD",
    settlement_status: "settled",
  });

  const latestQuery = useApiQuery(() => reconciliationApi.latest(token), [token]);
  const paymentsQuery = useApiQuery(() => reconciliationApi.payments(token), [token]);

  const latest = latestQuery.data;

  const filteredItems = useMemo(() => {
    const items = latest?.items || [];
    return items.filter((item) => {
      if (statusFilter && item.match_status !== statusFilter) return false;
      if (search) {
        const q = search.toLowerCase();
        const hit =
          (item.transaction_ref || "").toLowerCase().includes(q) ||
          (item.external_payment_id || "").toLowerCase().includes(q) ||
          (item.notes || "").toLowerCase().includes(q);
        if (!hit) return false;
      }
      return true;
    });
  }, [latest, statusFilter, search]);

  const matchRate = useMemo(() => {
    if (!latest || !latest.total_records_evaluated) return "0.0%";
    return `${((latest.matched_count / latest.total_records_evaluated) * 100).toFixed(1)}%`;
  }, [latest]);

  async function handleRunReconciliation() {
    setRunning(true);
    try {
      const res = await reconciliationApi.run(token);
      latestQuery.setData(res);
      pushToast({
        title: "Reconciliation batch completed",
        message: `Batch ${res.batch_id}: ${res.matched_count}/${res.total_records_evaluated} matched.`,
        tone: res.amount_mismatch_count > 0 ? "yellow" : "green",
      });
    } catch (err) {
      pushToast({ title: "Reconciliation failed", message: err.message, tone: "red" });
    } finally {
      setRunning(false);
    }
  }

  async function handleAddPayment(event) {
    event.preventDefault();
    const errors = validatePaymentRecordCreate(formValues);
    setFormErrors(errors);
    if (hasValidationErrors(errors)) return;

    setSaving(true);
    try {
      await reconciliationApi.addPayment(token, {
        external_payment_id: formValues.external_payment_id.trim(),
        transaction_ref: formValues.transaction_ref.trim(),
        gateway_name: formValues.gateway_name.trim() || "Stripe-Sim",
        amount_usd: Number(formValues.amount_usd),
        currency: formValues.currency,
        settlement_status: formValues.settlement_status,
      });
      pushToast({
        title: "External payment recorded",
        message: `${formValues.external_payment_id} added for reconciliation.`,
        tone: "green",
      });
      setAddOpen(false);
      paymentsQuery.refetch({ silent: true });
    } catch (err) {
      pushToast({ title: "Could not add payment", message: err.message, tone: "red" });
    } finally {
      setSaving(false);
    }
  }

  return (
    <div className="fs-page">
      <header className="page-header">
        <div>
          <span className="eyebrow">Ledger &amp; gateway matching</span>
          <h1>Payment Reconciliation</h1>
        </div>
        <div className="fs-header-actions">
          {canWrite && (
            <>
              <button
                type="button"
                className="fs-btn fs-btn--ghost"
                onClick={() => {
                  setFormErrors({});
                  setFormValues({
                    external_payment_id: `EXT-${Math.floor(10000 + Math.random() * 89999)}`,
                    transaction_ref: "",
                    gateway_name: "Stripe-Sim",
                    amount_usd: "",
                    currency: "USD",
                    settlement_status: "settled",
                  });
                  setAddOpen(true);
                }}
              >
                + Add Settlement Record
              </button>
              <button
                type="button"
                className="fs-btn fs-btn--primary"
                onClick={handleRunReconciliation}
                disabled={running}
              >
                {running ? "Reconciling..." : "Run Reconciliation Batch"}
              </button>
            </>
          )}
        </div>
      </header>

      <section className="metrics-grid">
        <MetricCard
          label="Match Rate"
          value={matchRate}
          subtitle={latest ? `Batch ${latest.batch_id}` : "No batch"}
          tone="green"
          icon="reconciliation"
        />
        <MetricCard
          label="Matched Records"
          value={latest?.matched_count ?? 0}
          subtitle={`of ${latest?.total_records_evaluated ?? 0} evaluated`}
          tone="blue"
          icon="audit"
        />
        <MetricCard
          label="Unmatched Items"
          value={(latest?.unmatched_transaction_count ?? 0) + (latest?.unmatched_payment_count ?? 0)}
          subtitle={`${latest?.unmatched_transaction_count ?? 0} internal • ${latest?.unmatched_payment_count ?? 0} external`}
          tone="yellow"
          icon="transactions"
        />
        <MetricCard
          label="Discrepancy Volume"
          value={formatCurrency(latest?.total_discrepancy_usd ?? 0, "USD", 2)}
          subtitle={`${latest?.amount_mismatch_count ?? 0} mismatches • ${latest?.duplicate_count ?? 0} duplicates`}
          tone={(latest?.total_discrepancy_usd ?? 0) > 0 ? "red" : "green"}
          icon="fraud"
        />
      </section>

      <Tabs
        activeTab={activeTab}
        onChange={setActiveTab}
        tabs={[
          { id: "items", label: "Reconciliation Diff Results", badge: latest?.items?.length ?? 0 },
          { id: "payments", label: "External Gateway Records", badge: paymentsQuery.data?.length ?? 0 },
        ]}
      />

      {activeTab === "items" ? (
        <section className="panel recent">
          <FilterBar
            searchValue={search}
            onSearchChange={setSearch}
            searchPlaceholder="Search transaction ref, external ID, or discrepancy note..."
            onReset={() => {
              setSearch("");
              setStatusFilter("");
            }}
            filters={[
              {
                key: "match_status",
                label: "Match Status",
                value: statusFilter,
                options: [
                  { value: "matched", label: "Matched" },
                  { value: "amount_mismatch", label: "Amount Mismatch" },
                  { value: "unmatched_internal", label: "Unmatched Internal" },
                  { value: "unmatched_external", label: "Unmatched External" },
                  { value: "duplicate", label: "Duplicate" },
                ],
                onChange: setStatusFilter,
              },
            ]}
          />

          <DataTable
            loading={latestQuery.loading}
            rows={filteredItems}
            exportFilename={`finsight-reconciliation-${latest?.batch_id || "latest"}.csv`}
            columns={[
              { key: "transaction_ref", label: "Internal Tx Ref" },
              { key: "external_payment_id", label: "External Payment ID" },
              {
                key: "match_status",
                label: "Match Status",
                render: (r) => <StatusBadge value={r.match_status} />,
              },
              {
                key: "discrepancy_amount_usd",
                label: "Discrepancy (USD)",
                align: "right",
                render: (r) => formatCurrency(r.discrepancy_amount_usd, "USD", 2),
              },
              { key: "notes", label: "Resolution Notes" },
              {
                key: "reconciled_at",
                label: "Reconciled At",
                render: (r) => formatDateTime(r.reconciled_at),
              },
            ]}
          />
        </section>
      ) : (
        <section className="panel recent">
          <DataTable
            loading={paymentsQuery.loading}
            rows={paymentsQuery.data || []}
            exportFilename="finsight-gateway-payments.csv"
            columns={[
              { key: "external_payment_id", label: "External Payment ID" },
              { key: "transaction_ref", label: "Transaction Ref" },
              { key: "gateway_name", label: "Gateway" },
              {
                key: "amount_usd",
                label: "Amount (USD)",
                align: "right",
                render: (r) => formatCurrency(r.amount_usd, "USD", 2),
              },
              { key: "currency", label: "Currency" },
              {
                key: "settlement_status",
                label: "Settlement",
                render: (r) => <StatusBadge value={r.settlement_status} />,
              },
              {
                key: "settled_at",
                label: "Settled At",
                render: (r) => formatDateTime(r.settled_at),
              },
            ]}
          />
        </section>
      )}

      <Modal
        open={addOpen}
        onClose={() => setAddOpen(false)}
        title="Add External Payment Settlement Record"
        subtitle="Simulated processor settlement feed"
      >
        <form id="payment-record-form" className="fs-form-grid" onSubmit={handleAddPayment}>
          <label className="fs-form-field">
            External Payment ID
            <input
              value={formValues.external_payment_id}
              onChange={(e) =>
                setFormValues({ ...formValues, external_payment_id: e.target.value })
              }
            />
            {formErrors.external_payment_id && (
              <span className="fs-field-error">{formErrors.external_payment_id}</span>
            )}
          </label>
          <label className="fs-form-field">
            Internal Transaction Ref
            <input
              value={formValues.transaction_ref}
              onChange={(e) => setFormValues({ ...formValues, transaction_ref: e.target.value })}
              placeholder="e.g. TXN-2026-0001"
            />
            {formErrors.transaction_ref && (
              <span className="fs-field-error">{formErrors.transaction_ref}</span>
            )}
          </label>
          <label className="fs-form-field">
            Gateway Name
            <input
              value={formValues.gateway_name}
              onChange={(e) => setFormValues({ ...formValues, gateway_name: e.target.value })}
            />
          </label>
          <label className="fs-form-field">
            Amount (USD)
            <input
              type="number"
              step="0.01"
              value={formValues.amount_usd}
              onChange={(e) => setFormValues({ ...formValues, amount_usd: e.target.value })}
            />
            {formErrors.amount_usd && (
              <span className="fs-field-error">{formErrors.amount_usd}</span>
            )}
          </label>
          <label className="fs-form-field">
            Currency
            <select
              value={formValues.currency}
              onChange={(e) => setFormValues({ ...formValues, currency: e.target.value })}
            >
              {SUPPORTED_CURRENCIES.map((c) => (
                <option key={c} value={c}>
                  {c}
                </option>
              ))}
            </select>
          </label>
          <label className="fs-form-field">
            Settlement Status
            <select
              value={formValues.settlement_status}
              onChange={(e) => setFormValues({ ...formValues, settlement_status: e.target.value })}
            >
              {["settled", "pending", "failed"].map((st) => (
                <option key={st} value={st}>
                  {titleCase(st)}
                </option>
              ))}
            </select>
          </label>
        </form>
        <div className="fs-modal__footer" style={{ paddingInline: 0, paddingBottom: 0, marginTop: 16 }}>
          <button type="button" className="fs-btn fs-btn--ghost" onClick={() => setAddOpen(false)}>
            Cancel
          </button>
          <button type="submit" form="payment-record-form" className="fs-btn fs-btn--primary" disabled={saving}>
            {saving ? "Saving..." : "Add Record"}
          </button>
        </div>
      </Modal>
    </div>
  );
}
