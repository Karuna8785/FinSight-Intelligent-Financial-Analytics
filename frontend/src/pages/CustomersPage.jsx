import { useState } from "react";
import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { customersApi } from "../api/endpoints";
import {
  ChartCard,
  DataTable,
  Drawer,
  FilterBar,
  MetricCard,
  Modal,
  PaginationBar,
  StatusBadge,
} from "../components";
import { useAlertStream } from "../context/AlertStreamContext";
import { useAuth } from "../context/AuthContext";
import { useApiQuery } from "../hooks/useApiQuery";
import { useDebouncedValue } from "../hooks/useDebouncedValue";
import { usePagination } from "../hooks/usePagination";
import {
  formatCompactCurrency,
  formatCurrency,
  formatDateShort,
  titleCase,
} from "../utils/formatters";
import { hasValidationErrors, validateCustomerCreate } from "../utils/validators";

const SEGMENTS = ["retail", "corporate", "vip", "sme"];
const TIERS = ["low", "medium", "high"];
const KYC_STATUSES = ["verified", "pending", "flagged"];

export function CustomersPage() {
  const { token, canWrite } = useAuth();
  const { pushToast } = useAlertStream();

  const [search, setSearch] = useState("");
  const debouncedSearch = useDebouncedValue(search, 250);
  const [segmentFilter, setSegmentFilter] = useState("");
  const [riskTierFilter, setRiskTierFilter] = useState("");
  const { page, pageSize, setPage, setPageSize, resetPage } = usePagination(20);

  const [selectedCustomerId, setSelectedCustomerId] = useState(null);
  const [createOpen, setCreateOpen] = useState(false);
  const [editMode, setEditMode] = useState(false);
  const [saving, setSaving] = useState(false);
  const [formErrors, setFormErrors] = useState({});
  const [formValues, setFormValues] = useState({
    customer_code: "",
    full_name: "",
    email: "",
    phone: "",
    country: "US",
    segment: "corporate",
    kyc_status: "verified",
    risk_tier: "low",
    account_balance_usd: "25000",
  });

  const customersQuery = useApiQuery(
    () =>
      customersApi.list(token, {
        search: debouncedSearch,
        segment: segmentFilter,
        risk_tier: riskTierFilter,
        page,
        page_size: pageSize,
      }),
    [token, debouncedSearch, segmentFilter, riskTierFilter, page, pageSize]
  );

  const detailQuery = useApiQuery(
    () => customersApi.get(token, selectedCustomerId),
    [token, selectedCustomerId],
    { enabled: Boolean(selectedCustomerId) }
  );

  const rows = customersQuery.data?.items || [];
  const meta = customersQuery.data?.meta;
  const profile = detailQuery.data;

  function openCreateModal() {
    setEditMode(false);
    setFormErrors({});
    setFormValues({
      customer_code: `CUST-${Math.floor(1000 + Math.random() * 9000)}`,
      full_name: "",
      email: "",
      phone: "",
      country: "US",
      segment: "corporate",
      kyc_status: "verified",
      risk_tier: "low",
      account_balance_usd: "15000",
    });
    setCreateOpen(true);
  }

  function openEditModal(customer) {
    setEditMode(true);
    setFormErrors({});
    setFormValues({
      id: customer.id,
      customer_code: customer.customer_code,
      full_name: customer.full_name,
      email: customer.email,
      phone: customer.phone || "",
      country: customer.country,
      segment: customer.segment,
      kyc_status: customer.kyc_status,
      risk_tier: customer.risk_tier,
      account_balance_usd: String(customer.account_balance_usd),
    });
    setCreateOpen(true);
  }

  async function handleSaveCustomer(event) {
    event.preventDefault();
    const errors = validateCustomerCreate(formValues);
    setFormErrors(errors);
    if (hasValidationErrors(errors)) return;

    setSaving(true);
    try {
      if (editMode && formValues.id) {
        await customersApi.update(token, formValues.id, {
          full_name: formValues.full_name.trim(),
          phone: formValues.phone.trim(),
          country: formValues.country.trim().toUpperCase(),
          segment: formValues.segment,
          kyc_status: formValues.kyc_status,
          risk_tier: formValues.risk_tier,
          account_balance_usd: Number(formValues.account_balance_usd),
        });
        pushToast({
          title: "Customer updated",
          message: `Updated ${formValues.full_name}.`,
          tone: "green",
        });
        detailQuery.refetch({ silent: true });
      } else {
        await customersApi.create(token, {
          customer_code: formValues.customer_code.trim(),
          full_name: formValues.full_name.trim(),
          email: formValues.email.trim(),
          phone: formValues.phone.trim(),
          country: formValues.country.trim().toUpperCase(),
          segment: formValues.segment,
          kyc_status: formValues.kyc_status,
          risk_tier: formValues.risk_tier,
          account_balance_usd: Number(formValues.account_balance_usd),
        });
        pushToast({
          title: "Customer profile created",
          message: `Onboarded ${formValues.full_name}.`,
          tone: "green",
        });
      }
      setCreateOpen(false);
      customersQuery.refetch({ silent: true });
    } catch (err) {
      pushToast({ title: "Save failed", message: err.message, tone: "red" });
    } finally {
      setSaving(false);
    }
  }

  return (
    <div className="fs-page">
      <header className="page-header">
        <div>
          <span className="eyebrow">Customer 360 &amp; KYC</span>
          <h1>Customer Profiles</h1>
        </div>
        <div className="fs-header-actions">
          {canWrite && (
            <button type="button" className="fs-btn fs-btn--primary" onClick={openCreateModal}>
              + Onboard Customer
            </button>
          )}
        </div>
      </header>

      <section className="panel recent">
        <FilterBar
          searchValue={search}
          onSearchChange={(val) => {
            setSearch(val);
            resetPage();
          }}
          searchPlaceholder="Search customer code, name, or email..."
          onReset={() => {
            setSearch("");
            setSegmentFilter("");
            setRiskTierFilter("");
            resetPage();
          }}
          filters={[
            {
              key: "segment",
              label: "Segment",
              value: segmentFilter,
              options: SEGMENTS.map((s) => ({ value: s, label: titleCase(s) })),
              onChange: (val) => {
                setSegmentFilter(val);
                resetPage();
              },
            },
            {
              key: "risk_tier",
              label: "Risk Tier",
              value: riskTierFilter,
              options: TIERS.map((t) => ({ value: t, label: titleCase(t) })),
              onChange: (val) => {
                setRiskTierFilter(val);
                resetPage();
              },
            },
          ]}
        />

        {customersQuery.error && <div className="error page-error">{customersQuery.error}</div>}

        <DataTable
          loading={customersQuery.loading}
          rows={rows}
          exportFilename="finsight-customers.csv"
          onRowClick={(c) => setSelectedCustomerId(c.id)}
          columns={[
            { key: "customer_code", label: "Code" },
            { key: "full_name", label: "Customer Name" },
            { key: "email", label: "Email" },
            { key: "segment", label: "Segment", render: (r) => titleCase(r.segment) },
            { key: "country", label: "Country" },
            { key: "kyc_status", label: "KYC", render: (r) => <StatusBadge value={r.kyc_status} /> },
            { key: "risk_tier", label: "Risk Tier", render: (r) => <StatusBadge value={r.risk_tier} /> },
            {
              key: "account_balance_usd",
              label: "Balance (USD)",
              align: "right",
              render: (r) => formatCurrency(r.account_balance_usd, "USD", 2),
            },
            {
              key: "created_at",
              label: "Onboarded",
              render: (r) => formatDateShort(r.created_at),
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

      <Drawer
        open={Boolean(selectedCustomerId)}
        onClose={() => setSelectedCustomerId(null)}
        subtitle="Customer 360 Intelligence"
        title={profile?.customer?.full_name || "Loading customer..."}
        width="lg"
        headerExtra={
          profile?.customer &&
          canWrite && (
            <button
              type="button"
              className="fs-btn fs-btn--ghost fs-btn--sm"
              onClick={() => openEditModal(profile.customer)}
            >
              Edit Profile
            </button>
          )
        }
      >
        {detailQuery.loading && !profile ? (
          <div className="loading">Loading Customer 360 telemetry...</div>
        ) : profile ? (
          <div className="fs-stack">
            <div className="fs-kv-grid">
              <div>
                <span>Customer Code</span>
                <strong>{profile.customer.customer_code}</strong>
              </div>
              <div>
                <span>Email &amp; Country</span>
                <strong>
                  {profile.customer.email} • {profile.customer.country}
                </strong>
              </div>
              <div>
                <span>Segment &amp; Balance</span>
                <strong>
                  {titleCase(profile.customer.segment)} •{" "}
                  {formatCurrency(profile.customer.account_balance_usd, "USD", 2)}
                </strong>
              </div>
              <div>
                <span>KYC / Risk Tier</span>
                <div className="fs-action-row" style={{ marginTop: 4 }}>
                  <StatusBadge value={profile.customer.kyc_status} />
                  <StatusBadge value={profile.customer.risk_tier} />
                </div>
              </div>
            </div>

            <div className="fs-two-col-grid">
              <MetricCard
                label="Total Inflow"
                value={formatCompactCurrency(profile.total_inflow_usd)}
                subtitle={`${profile.total_transactions} total transactions`}
                tone="green"
                icon="transactions"
              />
              <MetricCard
                label="Total Outflow"
                value={formatCompactCurrency(profile.total_outflow_usd)}
                subtitle={`${profile.suspicious_transactions} suspicious • ${profile.open_investigations} open cases`}
                tone={profile.suspicious_transactions > 0 ? "red" : "blue"}
                icon="fraud"
              />
            </div>

            <ChartCard eyebrow="Category mix" title="Spending by Category" height={200}>
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={profile.spending_by_category || []}>
                  <CartesianGrid strokeDasharray="3 3" vertical={false} />
                  <XAxis dataKey="category" tick={{ fontSize: 11 }} />
                  <YAxis tickFormatter={(v) => formatCompactCurrency(v)} tick={{ fontSize: 11 }} />
                  <Tooltip formatter={(v) => formatCurrency(v)} />
                  <Bar dataKey="amount_usd" name="Amount (USD)" fill="#0D2746" radius={[5, 5, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </ChartCard>

            <ChartCard eyebrow="Activity trend" title="Monthly Activity" height={190}>
              <ResponsiveContainer width="100%" height="100%">
                <AreaChart data={profile.monthly_activity || []}>
                  <CartesianGrid strokeDasharray="3 3" vertical={false} />
                  <XAxis dataKey="month" tick={{ fontSize: 11 }} />
                  <YAxis tickFormatter={(v) => formatCompactCurrency(v)} tick={{ fontSize: 11 }} />
                  <Tooltip formatter={(v) => formatCurrency(v)} />
                  <Area
                    type="monotone"
                    dataKey="outflow_usd"
                    name="Outflow"
                    stroke="#0D2746"
                    fill="#dce5ef"
                    strokeWidth={2}
                  />
                  <Area
                    type="monotone"
                    dataKey="inflow_usd"
                    name="Inflow"
                    stroke="#24784d"
                    fill="transparent"
                    strokeWidth={2}
                  />
                </AreaChart>
              </ResponsiveContainer>
            </ChartCard>

            <div>
              <h4 style={{ margin: "0 0 8px", color: "var(--fs-navy)" }}>Recent Transactions</h4>
              <DataTable
                rows={profile.recent_transactions || []}
                columns={[
                  { key: "transaction_ref", label: "Reference" },
                  { key: "merchant_name", label: "Merchant" },
                  {
                    key: "amount_usd",
                    label: "USD",
                    align: "right",
                    render: (r) => formatCurrency(r.amount_usd, "USD", 2),
                  },
                  { key: "status", label: "Status", render: (r) => <StatusBadge value={r.status} /> },
                ]}
              />
            </div>
          </div>
        ) : null}
      </Drawer>

      <Modal
        open={createOpen}
        onClose={() => setCreateOpen(false)}
        title={editMode ? "Edit Customer Profile" : "Onboard New Customer"}
        subtitle="KYC & financial profile attributes"
      >
        <form id="customer-form" className="fs-form-grid" onSubmit={handleSaveCustomer}>
          <label className="fs-form-field">
            Customer Code
            <input
              value={formValues.customer_code}
              disabled={editMode}
              onChange={(e) => setFormValues({ ...formValues, customer_code: e.target.value })}
            />
            {formErrors.customer_code && (
              <span className="fs-field-error">{formErrors.customer_code}</span>
            )}
          </label>

          <label className="fs-form-field">
            Full Name
            <input
              value={formValues.full_name}
              onChange={(e) => setFormValues({ ...formValues, full_name: e.target.value })}
            />
            {formErrors.full_name && <span className="fs-field-error">{formErrors.full_name}</span>}
          </label>

          <label className="fs-form-field">
            Email
            <input
              type="email"
              disabled={editMode}
              value={formValues.email}
              onChange={(e) => setFormValues({ ...formValues, email: e.target.value })}
            />
            {formErrors.email && <span className="fs-field-error">{formErrors.email}</span>}
          </label>

          <label className="fs-form-field">
            Phone
            <input
              value={formValues.phone}
              onChange={(e) => setFormValues({ ...formValues, phone: e.target.value })}
            />
          </label>

          <label className="fs-form-field">
            Country
            <input
              value={formValues.country}
              onChange={(e) => setFormValues({ ...formValues, country: e.target.value.toUpperCase() })}
              maxLength={8}
            />
          </label>

          <label className="fs-form-field">
            Account Balance (USD)
            <input
              type="number"
              step="0.01"
              value={formValues.account_balance_usd}
              onChange={(e) => setFormValues({ ...formValues, account_balance_usd: e.target.value })}
            />
            {formErrors.account_balance_usd && (
              <span className="fs-field-error">{formErrors.account_balance_usd}</span>
            )}
          </label>

          <label className="fs-form-field">
            Segment
            <select
              value={formValues.segment}
              onChange={(e) => setFormValues({ ...formValues, segment: e.target.value })}
            >
              {SEGMENTS.map((s) => (
                <option key={s} value={s}>
                  {titleCase(s)}
                </option>
              ))}
            </select>
          </label>

          <label className="fs-form-field">
            KYC Status
            <select
              value={formValues.kyc_status}
              onChange={(e) => setFormValues({ ...formValues, kyc_status: e.target.value })}
            >
              {KYC_STATUSES.map((k) => (
                <option key={k} value={k}>
                  {titleCase(k)}
                </option>
              ))}
            </select>
          </label>

          <label className="fs-form-field fs-form-field--full">
            Risk Tier
            <select
              value={formValues.risk_tier}
              onChange={(e) => setFormValues({ ...formValues, risk_tier: e.target.value })}
            >
              {TIERS.map((t) => (
                <option key={t} value={t}>
                  {titleCase(t)}
                </option>
              ))}
            </select>
          </label>
        </form>
        <div className="fs-modal__footer" style={{ paddingInline: 0, paddingBottom: 0, marginTop: 16 }}>
          <button type="button" className="fs-btn fs-btn--ghost" onClick={() => setCreateOpen(false)}>
            Cancel
          </button>
          <button type="submit" form="customer-form" className="fs-btn fs-btn--primary" disabled={saving}>
            {saving ? "Saving..." : editMode ? "Save Changes" : "Create Customer"}
          </button>
        </div>
      </Modal>
    </div>
  );
}
