import { useMemo, useState } from "react";
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { customersApi, transactionsApi } from "../api/endpoints";
import {
  ChartCard,
  DataTable,
  FilterBar,
  Modal,
  PaginationBar,
  StatusBadge,
  Tabs,
} from "../components";
import { useAlertStream } from "../context/AlertStreamContext";
import { useAuth } from "../context/AuthContext";
import { useApiQuery } from "../hooks/useApiQuery";
import { useDebouncedValue } from "../hooks/useDebouncedValue";
import { useLocalStorage } from "../hooks/useLocalStorage";
import { usePagination } from "../hooks/usePagination";
import {
  RISK_LEVELS,
  SUPPORTED_CURRENCIES,
  TRANSACTION_CHANNELS,
  TRANSACTION_STATUSES,
  formatCompactCurrency,
  formatCurrency,
  formatDateTime,
  titleCase,
} from "../utils/formatters";
import { hasValidationErrors, validateTransactionCreate } from "../utils/validators";
import { TransactionDrawer } from "./TransactionDrawer";

const DEFAULT_PRESETS = [
  { id: "all", name: "All Transactions", filters: { status: "", risk_level: "", currency: "", channel: "", is_suspicious: "" } },
  { id: "suspicious", name: "Suspicious Queue", filters: { status: "", risk_level: "", currency: "", channel: "", is_suspicious: "true" } },
  { id: "high_risk_wire", name: "High-Risk Wires", filters: { status: "", risk_level: "high", currency: "", channel: "wire", is_suspicious: "" } },
];

export function TransactionsPage() {
  const { token, canWrite } = useAuth();
  const { pushToast } = useAlertStream();
  const [activeTab, setActiveTab] = useState("ledger");

  const [search, setSearch] = useState("");
  const debouncedSearch = useDebouncedValue(search, 260);
  const [statusFilter, setStatusFilter] = useState("");
  const [riskFilter, setRiskFilter] = useState("");
  const [currencyFilter, setCurrencyFilter] = useState("");
  const [channelFilter, setChannelFilter] = useState("");
  const [suspiciousFilter, setSuspiciousFilter] = useState("");
  const [sortBy, setSortBy] = useState("transaction_time");
  const [sortDir, setSortDir] = useState("desc");
  const { page, pageSize, setPage, setPageSize, resetPage } = usePagination(20);

  const [presets, setPresets] = useLocalStorage("finsight_tx_presets", DEFAULT_PRESETS);
  const [selectedTx, setSelectedTx] = useState(null);

  const [createOpen, setCreateOpen] = useState(false);
  const [importOpen, setImportOpen] = useState(false);
  const [creating, setCreating] = useState(false);
  const [importing, setImporting] = useState(false);
  const [csvFile, setCsvFile] = useState(null);
  const [importResult, setImportResult] = useState(null);

  const [formValues, setFormValues] = useState({
    customer_id: "",
    merchant_name: "",
    merchant_category: "saas",
    channel: "card",
    country: "US",
    original_amount: "450",
    original_currency: "USD",
    direction: "outflow",
    status: "completed",
  });
  const [formErrors, setFormErrors] = useState({});

  const txQuery = useApiQuery(
    () =>
      transactionsApi.list(token, {
        search: debouncedSearch,
        status: statusFilter,
        risk_level: riskFilter,
        currency: currencyFilter,
        channel: channelFilter,
        is_suspicious: suspiciousFilter,
        sort_by: sortBy,
        sort_dir: sortDir,
        page,
        page_size: pageSize,
      }),
    [
      token,
      debouncedSearch,
      statusFilter,
      riskFilter,
      currencyFilter,
      channelFilter,
      suspiciousFilter,
      sortBy,
      sortDir,
      page,
      pageSize,
    ]
  );

  const customersQuery = useApiQuery(
    () => customersApi.list(token, { page: 1, page_size: 100 }),
    [token]
  );

  const fxQuery = useApiQuery(
    () => transactionsApi.multiCurrencyAnalytics(token),
    [token],
    { enabled: activeTab === "fx" }
  );

  const rows = txQuery.data?.items || [];
  const meta = txQuery.data?.meta;
  const customers = customersQuery.data?.items || [];

  const fxVolumeChart = useMemo(
    () =>
      (fxQuery.data?.currencies || []).map((c) => ({
        currency: c.currency,
        usd_equivalent: c.total_usd_equivalent,
        suspicious_count: c.suspicious_count,
      })),
    [fxQuery.data]
  );

  function resetFilters() {
    setSearch("");
    setStatusFilter("");
    setRiskFilter("");
    setCurrencyFilter("");
    setChannelFilter("");
    setSuspiciousFilter("");
    resetPage();
  }

  function applyPreset(preset) {
    const f = preset.filters;
    setStatusFilter(f.status || "");
    setRiskFilter(f.risk_level || "");
    setCurrencyFilter(f.currency || "");
    setChannelFilter(f.channel || "");
    setSuspiciousFilter(f.is_suspicious || "");
    resetPage();
  }

  function saveCurrentPreset() {
    const name = window.prompt("Name for this filter preset:");
    if (!name || !name.trim()) return;
    const next = {
      id: `custom-${Date.now()}`,
      name: name.trim(),
      filters: {
        status: statusFilter,
        risk_level: riskFilter,
        currency: currencyFilter,
        channel: channelFilter,
        is_suspicious: suspiciousFilter,
      },
    };
    setPresets((prev) => [...prev, next]);
    pushToast({ title: "Preset saved", message: `Saved "${next.name}".`, tone: "green" });
  }

  async function handleCreateSubmit(event) {
    event.preventDefault();
    const errors = validateTransactionCreate(formValues);
    setFormErrors(errors);
    if (hasValidationErrors(errors)) return;

    setCreating(true);
    try {
      const created = await transactionsApi.create(token, {
        ...formValues,
        customer_id: Number(formValues.customer_id),
        original_amount: Number(formValues.original_amount),
      });
      pushToast({
        title: "Transaction created",
        message: `${created.transaction_ref} recorded (${formatCurrency(created.amount_usd, "USD", 2)}).`,
        tone: created.is_suspicious ? "yellow" : "green",
      });
      setCreateOpen(false);
      setFormErrors({});
      txQuery.refetch({ silent: true });
    } catch (err) {
      pushToast({ title: "Creation failed", message: err.message, tone: "red" });
    } finally {
      setCreating(false);
    }
  }

  async function handleCsvImport(event) {
    event.preventDefault();
    if (!csvFile) return;
    setImporting(true);
    try {
      const result = await transactionsApi.importCsv(token, csvFile);
      setImportResult(result);
      pushToast({
        title: "CSV import finished",
        message: `Imported ${result.imported_count} of ${result.total_rows} rows (${result.flagged_count} flagged).`,
        tone: result.failed_count > 0 ? "yellow" : "green",
      });
      txQuery.refetch({ silent: true });
    } catch (err) {
      pushToast({ title: "CSV import failed", message: err.message, tone: "red" });
    } finally {
      setImporting(false);
    }
  }

  return (
    <div className="fs-page">
      <header className="page-header">
        <div>
          <span className="eyebrow">Payment monitoring &amp; FX</span>
          <h1>Transactions</h1>
        </div>
        <div className="fs-header-actions">
          {canWrite && (
            <>
              <button
                type="button"
                className="fs-btn fs-btn--ghost"
                onClick={() => {
                  setImportResult(null);
                  setCsvFile(null);
                  setImportOpen(true);
                }}
              >
                Bulk CSV Import
              </button>
              <button
                type="button"
                className="fs-btn fs-btn--primary"
                onClick={() => {
                  if (!formValues.customer_id && customers[0]) {
                    setFormValues((prev) => ({ ...prev, customer_id: String(customers[0].id) }));
                  }
                  setCreateOpen(true);
                }}
              >
                + New Transaction
              </button>
            </>
          )}
        </div>
      </header>

      <Tabs
        activeTab={activeTab}
        onChange={setActiveTab}
        tabs={[
          { id: "ledger", label: "Transaction Ledger", badge: meta?.total ?? null },
          { id: "fx", label: "Multi-Currency & Simulated FX" },
        ]}
      />

      {activeTab === "ledger" ? (
        <section className="panel recent">
          <div className="fs-preset-strip">
            <span className="fs-muted">Saved presets:</span>
            {presets.map((preset) => (
              <button
                key={preset.id}
                type="button"
                className="fs-chip-btn"
                onClick={() => applyPreset(preset)}
              >
                {preset.name}
              </button>
            ))}
            <button type="button" className="fs-chip-btn is-accent" onClick={saveCurrentPreset}>
              + Save current filter
            </button>
          </div>

          <FilterBar
            searchValue={search}
            onSearchChange={(val) => {
              setSearch(val);
              resetPage();
            }}
            searchPlaceholder="Search reference, merchant, or customer..."
            onReset={resetFilters}
            filters={[
              {
                key: "status",
                label: "Status",
                value: statusFilter,
                options: TRANSACTION_STATUSES.map((s) => ({ value: s, label: titleCase(s) })),
                onChange: (v) => {
                  setStatusFilter(v);
                  resetPage();
                },
              },
              {
                key: "risk_level",
                label: "Risk Level",
                value: riskFilter,
                options: RISK_LEVELS.map((r) => ({ value: r, label: titleCase(r) })),
                onChange: (v) => {
                  setRiskFilter(v);
                  resetPage();
                },
              },
              {
                key: "currency",
                label: "Currency",
                value: currencyFilter,
                options: SUPPORTED_CURRENCIES,
                onChange: (v) => {
                  setCurrencyFilter(v);
                  resetPage();
                },
              },
              {
                key: "channel",
                label: "Channel",
                value: channelFilter,
                options: TRANSACTION_CHANNELS.map((c) => ({ value: c, label: titleCase(c) })),
                onChange: (v) => {
                  setChannelFilter(v);
                  resetPage();
                },
              },
              {
                key: "is_suspicious",
                label: "Suspicious",
                value: suspiciousFilter,
                options: [
                  { value: "true", label: "Suspicious only" },
                  { value: "false", label: "Clear only" },
                ],
                onChange: (v) => {
                  setSuspiciousFilter(v);
                  resetPage();
                },
              },
            ]}
          />

          {txQuery.error && <div className="error page-error">{txQuery.error}</div>}

          <DataTable
            loading={txQuery.loading}
            rows={rows}
            exportFilename={`finsight-transactions-page-${page}.csv`}
            sortBy={sortBy}
            sortDir={sortDir}
            onSortChange={(col, dir) => {
              setSortBy(col);
              setSortDir(dir);
            }}
            onRowClick={(tx) => setSelectedTx(tx)}
            columns={[
              { key: "transaction_ref", label: "Reference" },
              { key: "customer_name", label: "Customer" },
              { key: "merchant_name", label: "Merchant" },
              { key: "channel", label: "Channel", render: (r) => titleCase(r.channel) },
              {
                key: "original_amount",
                label: "Original",
                align: "right",
                render: (r) => formatCurrency(r.original_amount, r.original_currency, 2),
              },
              {
                key: "amount_usd",
                label: "USD Eq.",
                align: "right",
                render: (r) => formatCurrency(r.amount_usd, "USD", 2),
              },
              {
                key: "status",
                label: "Status",
                render: (r) => <StatusBadge value={r.status} />,
              },
              {
                key: "risk_score",
                label: "Risk Score",
                sortable: false,
                render: (r) =>
                  r.risk_score ? (
                    <StatusBadge
                      value={r.risk_score.risk_level}
                      label={`${titleCase(r.risk_score.risk_level)} (${Math.round(r.risk_score.numeric_score)})`}
                    />
                  ) : (
                    <StatusBadge value="pending" />
                  ),
              },
              {
                key: "transaction_time",
                label: "Timestamp",
                render: (r) => formatDateTime(r.transaction_time),
              },
            ]}
          />

          <PaginationBar
            meta={meta}
            page={page}
            pageSize={pageSize}
            onPageChange={setPage}
            onPageSizeChange={setPageSize}
          />
        </section>
      ) : (
        <div className="fs-stack">
          {fxQuery.data?.disclaimer && (
            <div className="fs-info-banner">
              <strong>Simulated FX Notice:</strong> {fxQuery.data.disclaimer}
            </div>
          )}
          <ChartCard
            eyebrow="Currency exposure"
            title="USD Equivalent Volume by Currency"
            subtitle="Simulated FX Rates"
            height={280}
          >
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={fxVolumeChart}>
                <CartesianGrid strokeDasharray="3 3" vertical={false} />
                <XAxis dataKey="currency" />
                <YAxis tickFormatter={(val) => formatCompactCurrency(val)} />
                <Tooltip formatter={(val) => formatCurrency(val)} />
                <Bar dataKey="usd_equivalent" name="USD Equivalent" fill="#0D2746" radius={[6, 6, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </ChartCard>
          <section className="panel recent">
            <DataTable
              loading={fxQuery.loading}
              rows={fxQuery.data?.currencies || []}
              exportFilename="finsight-fx-analytics.csv"
              columns={[
                { key: "currency", label: "Currency" },
                { key: "simulated_rate_to_usd", label: "Sim Rate → USD", align: "right" },
                { key: "transaction_count", label: "Transactions", align: "right" },
                {
                  key: "total_original_amount",
                  label: "Original Volume",
                  align: "right",
                  render: (r) => formatCurrency(r.total_original_amount, r.currency, 2),
                },
                {
                  key: "total_usd_equivalent",
                  label: "USD Equivalent",
                  align: "right",
                  render: (r) => formatCurrency(r.total_usd_equivalent, "USD", 2),
                },
                { key: "suspicious_count", label: "Suspicious", align: "right" },
              ]}
            />
          </section>
        </div>
      )}

      <Modal
        open={createOpen}
        onClose={() => setCreateOpen(false)}
        title="Record New Transaction"
        subtitle="Automatic FX conversion & real-time risk scoring"
      >
        <form id="create-tx-form" className="fs-form-grid" onSubmit={handleCreateSubmit}>
          <label className="fs-form-field fs-form-field--full">
            Customer
            <select
              value={formValues.customer_id}
              onChange={(e) => setFormValues({ ...formValues, customer_id: e.target.value })}
            >
              <option value="">Select customer...</option>
              {customers.map((c) => (
                <option key={c.id} value={c.id}>
                  {c.customer_code} — {c.full_name} ({c.country})
                </option>
              ))}
            </select>
            {formErrors.customer_id && <span className="fs-field-error">{formErrors.customer_id}</span>}
          </label>

          <label className="fs-form-field">
            Merchant Name
            <input
              value={formValues.merchant_name}
              onChange={(e) => setFormValues({ ...formValues, merchant_name: e.target.value })}
              placeholder="e.g. CloudVault Ltd"
            />
            {formErrors.merchant_name && <span className="fs-field-error">{formErrors.merchant_name}</span>}
          </label>

          <label className="fs-form-field">
            Merchant Category
            <input
              value={formValues.merchant_category}
              onChange={(e) => setFormValues({ ...formValues, merchant_category: e.target.value })}
              placeholder="e.g. saas, wire_transfer, retail"
            />
            {formErrors.merchant_category && (
              <span className="fs-field-error">{formErrors.merchant_category}</span>
            )}
          </label>

          <label className="fs-form-field">
            Original Amount
            <input
              type="number"
              step="0.01"
              value={formValues.original_amount}
              onChange={(e) => setFormValues({ ...formValues, original_amount: e.target.value })}
            />
            {formErrors.original_amount && (
              <span className="fs-field-error">{formErrors.original_amount}</span>
            )}
          </label>

          <label className="fs-form-field">
            Currency
            <select
              value={formValues.original_currency}
              onChange={(e) => setFormValues({ ...formValues, original_currency: e.target.value })}
            >
              {SUPPORTED_CURRENCIES.map((cur) => (
                <option key={cur} value={cur}>
                  {cur}
                </option>
              ))}
            </select>
          </label>

          <label className="fs-form-field">
            Channel
            <select
              value={formValues.channel}
              onChange={(e) => setFormValues({ ...formValues, channel: e.target.value })}
            >
              {TRANSACTION_CHANNELS.map((ch) => (
                <option key={ch} value={ch}>
                  {titleCase(ch)}
                </option>
              ))}
            </select>
          </label>

          <label className="fs-form-field">
            Country Code
            <input
              value={formValues.country}
              onChange={(e) => setFormValues({ ...formValues, country: e.target.value.toUpperCase() })}
              maxLength={8}
            />
            {formErrors.country && <span className="fs-field-error">{formErrors.country}</span>}
          </label>

          <label className="fs-form-field">
            Direction
            <select
              value={formValues.direction}
              onChange={(e) => setFormValues({ ...formValues, direction: e.target.value })}
            >
              <option value="outflow">Outflow</option>
              <option value="inflow">Inflow</option>
            </select>
          </label>

          <label className="fs-form-field">
            Initial Status
            <select
              value={formValues.status}
              onChange={(e) => setFormValues({ ...formValues, status: e.target.value })}
            >
              {TRANSACTION_STATUSES.map((st) => (
                <option key={st} value={st}>
                  {titleCase(st)}
                </option>
              ))}
            </select>
          </label>
        </form>
        <div className="fs-modal__footer" style={{ paddingInline: 0, paddingBottom: 0, marginTop: 16 }}>
          <button type="button" className="fs-btn fs-btn--ghost" onClick={() => setCreateOpen(false)}>
            Cancel
          </button>
          <button type="submit" form="create-tx-form" className="fs-btn fs-btn--primary" disabled={creating}>
            {creating ? "Submitting..." : "Create Transaction"}
          </button>
        </div>
      </Modal>

      <Modal
        open={importOpen}
        onClose={() => setImportOpen(false)}
        title="Bulk CSV Transaction Import"
        subtitle="Batch ingestion with automated risk scoring"
      >
        <form onSubmit={handleCsvImport} className="fs-stack">
          <p className="fs-muted">
            Required columns: <code>customer_code</code> (or <code>customer_id</code>),{" "}
            <code>merchant_name</code>, <code>merchant_category</code>, <code>original_amount</code>,{" "}
            <code>original_currency</code>, <code>channel</code>, <code>country</code>,{" "}
            <code>direction</code>.
          </p>
          <input
            type="file"
            accept=".csv,text/csv"
            onChange={(e) => setCsvFile(e.target.files?.[0] || null)}
          />
          {importResult && (
            <div className="fs-import-summary">
              <strong>Import Summary</strong>
              <p>
                Total: {importResult.total_rows} • Imported: {importResult.imported_count} • Flagged:{" "}
                {importResult.flagged_count} • Failed: {importResult.failed_count}
              </p>
            </div>
          )}
          <div className="fs-action-row">
            <button type="button" className="fs-btn fs-btn--ghost" onClick={() => setImportOpen(false)}>
              Close
            </button>
            <button type="submit" className="fs-btn fs-btn--primary" disabled={!csvFile || importing}>
              {importing ? "Uploading..." : "Upload & Import"}
            </button>
          </div>
        </form>
      </Modal>

      <TransactionDrawer
        transaction={selectedTx}
        open={Boolean(selectedTx)}
        onClose={() => setSelectedTx(null)}
        onUpdated={() => {
          txQuery.refetch({ silent: true });
          setSelectedTx(null);
        }}
      />
    </div>
  );
}
