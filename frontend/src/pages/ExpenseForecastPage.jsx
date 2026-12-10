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
import { analyticsApi } from "../api/endpoints";
import { ChartCard, DataTable, MetricCard, StatusBadge } from "../components";
import { useAuth } from "../context/AuthContext";
import { useApiQuery } from "../hooks/useApiQuery";
import { formatCompactCurrency, formatCurrency, titleCase } from "../utils/formatters";

export function ExpenseForecastPage() {
  const { token } = useAuth();
  const [horizon, setHorizon] = useState(6);

  const expensesQuery = useApiQuery(() => analyticsApi.expenses(token), [token]);
  const forecastQuery = useApiQuery(() => analyticsApi.forecast(token, horizon), [token, horizon]);

  const expenses = expensesQuery.data;
  const forecast = forecastQuery.data;

  return (
    <div className="fs-page">
      <header className="page-header">
        <div>
          <span className="eyebrow">Spend intelligence &amp; projections</span>
          <h1>Expense Patterns &amp; Cash Flow Forecast</h1>
        </div>
        <div className="fs-header-actions">
          <label className="fs-filter-select">
            <span>Forecast Horizon</span>
            <select value={horizon} onChange={(e) => setHorizon(Number(e.target.value))}>
              {[3, 4, 6, 9, 12].map((m) => (
                <option key={m} value={m}>
                  {m} months
                </option>
              ))}
            </select>
          </label>
        </div>
      </header>

      <section className="metrics-grid">
        <MetricCard
          label="Total Expenses"
          value={formatCurrency(expenses?.total_expense_usd ?? 0)}
          subtitle="Settled outflow volume"
          tone="blue"
          icon="analytics"
        />
        <MetricCard
          label="Average Expense"
          value={formatCurrency(expenses?.average_expense_usd ?? 0, "USD", 2)}
          subtitle="Mean outflow ticket"
          tone="green"
          icon="transactions"
        />
        <MetricCard
          label="Detected Anomalies"
          value={expenses?.unusual_patterns?.length ?? 0}
          subtitle="Statistical spend outliers"
          tone="red"
          icon="fraud"
        />
        <MetricCard
          label="Forecast Model"
          value={forecast?.model_type || "Ridge"}
          subtitle={`${horizon}-month projection`}
          tone="yellow"
          icon="analytics"
        />
      </section>

      {forecast?.disclaimer && (
        <div className="fs-info-banner">
          <strong>Forecasting Methodology:</strong> {forecast.disclaimer}
        </div>
      )}

      <section className="fs-two-col-grid">
        <ChartCard eyebrow="Ridge projection" title="Inflow vs Outflow Forecast" height={280}>
          <ResponsiveContainer width="100%" height="100%">
            <AreaChart data={forecast?.series || []}>
              <CartesianGrid strokeDasharray="3 3" vertical={false} />
              <XAxis dataKey="month" tick={{ fontSize: 11 }} />
              <YAxis tickFormatter={(v) => formatCompactCurrency(v)} tick={{ fontSize: 11 }} />
              <Tooltip formatter={(v) => formatCurrency(v)} />
              <Area type="monotone" dataKey="inflow_usd" name="Inflow" stroke="#24784d" fill="#e5f4ec" strokeWidth={2} />
              <Area type="monotone" dataKey="outflow_usd" name="Outflow" stroke="#0D2746" fill="#dce5ef" strokeWidth={2} />
            </AreaChart>
          </ResponsiveContainer>
        </ChartCard>

        <ChartCard eyebrow="Spend taxonomy" title="Expense Volume by Category" height={280}>
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={expenses?.by_category || []}>
              <CartesianGrid strokeDasharray="3 3" vertical={false} />
              <XAxis dataKey="category" tickFormatter={(v) => titleCase(v)} tick={{ fontSize: 11 }} />
              <YAxis tickFormatter={(v) => formatCompactCurrency(v)} tick={{ fontSize: 11 }} />
              <Tooltip formatter={(v) => formatCurrency(v)} />
              <Bar dataKey="total_usd" name="Total Expense" fill="#0D2746" radius={[5, 5, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </ChartCard>
      </section>

      <section className="fs-two-col-grid">
        <article className="panel recent">
          <div className="panel-header">
            <div>
              <span>Merchants</span>
              <h3>Top Expense Merchants</h3>
            </div>
          </div>
          <DataTable
            loading={expensesQuery.loading}
            rows={expenses?.top_merchants || []}
            exportFilename="finsight-top-merchants.csv"
            columns={[
              { key: "merchant_name", label: "Merchant" },
              { key: "transaction_count", label: "Count", align: "right" },
              {
                key: "total_usd",
                label: "Total Spend",
                align: "right",
                render: (r) => formatCurrency(r.total_usd, "USD", 2),
              },
            ]}
          />
        </article>

        <article className="panel recent">
          <div className="panel-header">
            <div>
              <span>Outliers</span>
              <h3>Unusual Expense Patterns</h3>
            </div>
          </div>
          <DataTable
            loading={expensesQuery.loading}
            rows={expenses?.unusual_patterns || []}
            exportFilename="finsight-expense-anomalies.csv"
            columns={[
              { key: "transaction_ref", label: "Tx Ref" },
              { key: "merchant_name", label: "Merchant" },
              {
                key: "amount_usd",
                label: "Amount",
                align: "right",
                render: (r) => formatCurrency(r.amount_usd, "USD", 2),
              },
              {
                key: "z_score",
                label: "Z-Score",
                align: "right",
                render: (r) => <StatusBadge value="high" label={`${Number(r.z_score || 0).toFixed(2)}σ`} />,
              },
            ]}
          />
        </article>
      </section>
    </div>
  );
}
