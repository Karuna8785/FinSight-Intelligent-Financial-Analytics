import { useMemo, useState } from "react";
import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { analyticsApi, governanceApi, riskApi, transactionsApi } from "../api/endpoints";
import { ChartCard, DataTable, MetricCard, StatusBadge } from "../components";
import { useAlertStream } from "../context/AlertStreamContext";
import { useAuth } from "../context/AuthContext";
import { useApiQuery } from "../hooks/useApiQuery";
import {
  downloadBlob,
  formatCompactCurrency,
  formatCurrency,
  formatDateTime,
  formatNumber,
  formatRelativeTime,
  titleCase,
} from "../utils/formatters";
import { TransactionDrawer } from "./TransactionDrawer";

const RISK_COLORS = {
  low: "#24784d",
  medium: "#f2b705",
  high: "#d97706",
  critical: "#a72f26",
};

export function DashboardPage({ onNavigate }) {
  const { token, user } = useAuth();
  const { alerts, openAlertsCount, wsStatus, pushToast } = useAlertStream();
  const [horizonMonths, setHorizonMonths] = useState(6);
  const [downloadingReport, setDownloadingReport] = useState(false);
  const [selectedTx, setSelectedTx] = useState(null);

  const dashboardQuery = useApiQuery(() => analyticsApi.dashboard(token), [token]);
  const forecastQuery = useApiQuery(
    () => analyticsApi.forecast(token, horizonMonths),
    [token, horizonMonths]
  );
  const riskQuery = useApiQuery(() => riskApi.distribution(token), [token]);
  const recentTxQuery = useApiQuery(
    () => transactionsApi.list(token, { page: 1, page_size: 8, sort_by: "transaction_time", sort_dir: "desc" }),
    [token]
  );

  const dashboard = dashboardQuery.data;
  const forecast = forecastQuery.data;
  const riskDist = riskQuery.data;
  const recentRows = recentTxQuery.data?.items || [];

  const cashflowChartData = useMemo(() => {
    if (!forecast?.series) return [];
    return forecast.series.map((pt) => ({
      month: pt.month,
      actual: pt.is_forecast ? null : pt.net_cash_flow_usd,
      forecast: pt.is_forecast ? pt.net_cash_flow_usd : null,
      inflow: pt.inflow_usd,
      outflow: pt.outflow_usd,
    }));
  }, [forecast]);

  async function handleDownloadSuspiciousCsv() {
    setDownloadingReport(true);
    try {
      const { blob } = await governanceApi.downloadSuspiciousCsv(token);
      downloadBlob(`finsight-suspicious-report-${new Date().toISOString().slice(0, 10)}.csv`, blob);
      pushToast({
        title: "Report downloaded",
        message: "Suspicious transactions CSV exported and logged to reports history.",
        tone: "green",
      });
    } catch (err) {
      pushToast({ title: "Report export failed", message: err.message, tone: "red" });
    } finally {
      setDownloadingReport(false);
    }
  }

  function refreshAll() {
    dashboardQuery.refetch({ silent: true });
    forecastQuery.refetch({ silent: true });
    riskQuery.refetch({ silent: true });
    recentTxQuery.refetch({ silent: true });
  }

  if (dashboardQuery.error) {
    return <div className="error page-error">{dashboardQuery.error}</div>;
  }

  if (dashboardQuery.loading && !dashboard) {
    return <div className="loading">Loading financial intelligence...</div>;
  }

  const firstName = user?.full_name?.split(" ")[0] || "Analyst";

  return (
    <div className="fs-page">
      <header className="page-header">
        <div>
          <span className="eyebrow">Executive overview</span>
          <h1>Welcome back, {firstName}</h1>
        </div>
        <div className="fs-header-actions">
          <span className={`fs-ws-pill fs-ws-pill--${wsStatus}`}>
            <span className="fs-ws-pill__dot" />
            Live stream: {wsStatus}
          </span>
          <button type="button" className="fs-btn fs-btn--ghost" onClick={refreshAll}>
            Refresh
          </button>
          <button
            type="button"
            className="fs-btn fs-btn--primary"
            onClick={handleDownloadSuspiciousCsv}
            disabled={downloadingReport}
          >
            {downloadingReport ? "Exporting..." : "Export Suspicious CSV"}
          </button>
        </div>
      </header>

      <section className="metrics-grid">
        <MetricCard
          label="Total Transaction Volume"
          value={formatCurrency(dashboard?.total_value_usd)}
          subtitle={`${formatNumber(dashboard?.total_transactions)} total transactions`}
          change={`${formatNumber(dashboard?.successful_transactions)} settled`}
          tone="blue"
          icon="transactions"
          onClick={() => onNavigate?.("transactions")}
        />
        <MetricCard
          label="Net Cash Flow"
          value={formatCurrency(dashboard?.net_cash_flow_usd)}
          subtitle={`Inflow ${formatCompactCurrency(dashboard?.total_revenue_usd)} • Outflow ${formatCompactCurrency(dashboard?.total_outflow_usd)}`}
          change="Healthy liquidity"
          tone="green"
          icon="analytics"
          onClick={() => onNavigate?.("analytics")}
        />
        <MetricCard
          label="Suspicious Activity"
          value={formatNumber(dashboard?.suspicious_transactions)}
          subtitle={`${dashboard?.fraud_detection_rate_pct ?? 0}% detection rate`}
          change="Review queue"
          tone="yellow"
          icon="fraud"
          onClick={() => onNavigate?.("fraud")}
        />
        <MetricCard
          label="Open Alerts & Cases"
          value={`${openAlertsCount || dashboard?.unread_alerts || 0} / ${dashboard?.open_investigations ?? 0}`}
          subtitle="Unread alerts / open investigations"
          change="Governance"
          tone="red"
          icon="investigations"
          onClick={() => onNavigate?.("investigations")}
        />
      </section>

      <section className="dashboard-grid">
        <ChartCard
          eyebrow="Cash flow & Ridge regression"
          title="Actual & Forecast Net Cash Flow"
          subtitle={forecast?.model_type || "USD"}
          height={290}
          action={
            <select
              className="fs-compact-select"
              value={horizonMonths}
              onChange={(e) => setHorizonMonths(Number(e.target.value))}
              aria-label="Forecast horizon months"
            >
              {[3, 6, 9, 12].map((m) => (
                <option key={m} value={m}>
                  +{m}m horizon
                </option>
              ))}
            </select>
          }
        >
          <ResponsiveContainer width="100%" height="100%">
            <AreaChart data={cashflowChartData}>
              <defs>
                <linearGradient id="fsCashActual" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="5%" stopColor="#0D2746" stopOpacity={0.28} />
                  <stop offset="95%" stopColor="#0D2746" stopOpacity={0} />
                </linearGradient>
              </defs>
              <CartesianGrid strokeDasharray="3 3" vertical={false} />
              <XAxis dataKey="month" tick={{ fontSize: 11 }} />
              <YAxis tickFormatter={(val) => formatCompactCurrency(val)} tick={{ fontSize: 11 }} />
              <Tooltip formatter={(val) => formatCurrency(val)} />
              <Area
                type="monotone"
                dataKey="actual"
                name="Actual Net Flow"
                stroke="#0D2746"
                fill="url(#fsCashActual)"
                strokeWidth={3}
                connectNulls
              />
              <Area
                type="monotone"
                dataKey="forecast"
                name="Forecast Net Flow"
                stroke="#F2B705"
                fill="transparent"
                strokeWidth={3}
                strokeDasharray="6 4"
                connectNulls
              />
            </AreaChart>
          </ResponsiveContainer>
        </ChartCard>

        <article className="panel fs-activity-panel">
          <div className="panel-header">
            <div>
              <span>Real-time feed</span>
              <h3>Active Alerts</h3>
            </div>
            <button
              type="button"
              className="fs-btn fs-btn--ghost fs-btn--sm"
              onClick={() => onNavigate?.("investigations")}
            >
              View all
            </button>
          </div>
          <div className="fs-alert-feed">
            {alerts.length === 0 ? (
              <p className="fs-muted">No alerts recorded yet. Live WebSocket listener active.</p>
            ) : (
              alerts.slice(0, 5).map((alert) => (
                <div key={alert.id} className="fs-alert-item">
                  <StatusBadge value={alert.severity} />
                  <div className="fs-alert-item__text">
                    <strong>{alert.title}</strong>
                    <small>
                      {alert.message} • {formatRelativeTime(alert.created_at)}
                    </small>
                  </div>
                </div>
              ))
            )}
          </div>
        </article>
      </section>

      <section className="fs-two-col-grid">
        <ChartCard
          eyebrow="Risk stratification"
          title="Transaction Risk Distribution"
          subtitle={riskDist ? `Avg score: ${riskDist.average_score}` : ""}
          height={240}
        >
          <ResponsiveContainer width="100%" height="100%">
            <PieChart>
              <Pie
                data={riskDist?.distribution || []}
                dataKey="count"
                nameKey="risk_level"
                innerRadius={52}
                outerRadius={82}
                paddingAngle={3}
              >
                {(riskDist?.distribution || []).map((entry) => (
                  <Cell
                    key={entry.risk_level}
                    fill={RISK_COLORS[entry.risk_level] || "#8b96a3"}
                  />
                ))}
              </Pie>
              <Tooltip formatter={(val, name) => [`${val} tx`, titleCase(name)]} />
            </PieChart>
          </ResponsiveContainer>
        </ChartCard>

        <ChartCard
          eyebrow="Payment rails"
          title="Volume by Channel"
          subtitle="USD equivalent"
          height={240}
        >
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={dashboard?.channel_breakdown || []}>
              <CartesianGrid strokeDasharray="3 3" vertical={false} />
              <XAxis dataKey="channel" tickFormatter={(v) => titleCase(v)} tick={{ fontSize: 11 }} />
              <YAxis tickFormatter={(val) => formatCompactCurrency(val)} tick={{ fontSize: 11 }} />
              <Tooltip formatter={(val) => formatCurrency(val)} />
              <Bar dataKey="volume_usd" name="Volume (USD)" fill="#0D2746" radius={[6, 6, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </ChartCard>
      </section>

      <section className="panel recent">
        <div className="panel-header">
          <div>
            <span>Transactions</span>
            <h3>Recent Activity (click any row to inspect)</h3>
          </div>
          <button
            type="button"
            className="fs-btn fs-btn--ghost fs-btn--sm"
            onClick={() => onNavigate?.("transactions")}
          >
            Open full ledger
          </button>
        </div>
        <DataTable
          loading={recentTxQuery.loading}
          rows={recentRows}
          onRowClick={(tx) => setSelectedTx(tx)}
          columns={[
            { key: "transaction_ref", label: "Reference" },
            { key: "customer_name", label: "Customer" },
            { key: "merchant_name", label: "Merchant" },
            { key: "channel", label: "Channel", render: (r) => titleCase(r.channel) },
            {
              key: "amount_usd",
              label: "Amount (USD)",
              align: "right",
              render: (r) => formatCurrency(r.amount_usd, "USD", 2),
            },
            {
              key: "status",
              label: "Status",
              render: (r) => <StatusBadge value={r.status} />,
            },
            {
              key: "risk_level",
              label: "Risk",
              rawValue: (r) => r.risk_score?.numeric_score ?? 0,
              render: (r) => (
                <StatusBadge
                  value={r.risk_score?.risk_level || "pending"}
                  label={
                    r.risk_score
                      ? `${titleCase(r.risk_score.risk_level)} (${Math.round(r.risk_score.numeric_score)})`
                      : "Pending"
                  }
                />
              ),
            },
            {
              key: "transaction_time",
              label: "Timestamp",
              render: (r) => formatDateTime(r.transaction_time),
            },
          ]}
        />
      </section>

      <TransactionDrawer
        transaction={selectedTx}
        open={Boolean(selectedTx)}
        onClose={() => setSelectedTx(null)}
        onUpdated={refreshAll}
      />
    </div>
  );
}
