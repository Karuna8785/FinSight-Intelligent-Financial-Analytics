import { useEffect, useMemo, useState } from "react";
import {
  Area,
  AreaChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

const API = "http://127.0.0.1:8000/api/v1";

const formatCurrency = (value) =>
  new Intl.NumberFormat("en-US", {
    style: "currency",
    currency: "USD",
    maximumFractionDigits: 0,
  }).format(value || 0);

async function api(path, token, options = {}) {
  const response = await fetch(`${API}${path}`, {
    ...options,
    headers: {
      "Content-Type": "application/json",
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
      ...options.headers,
    },
  });
  if (!response.ok) throw new Error((await response.text()) || `Request failed: ${response.status}`);
  return response.json();
}

function Logo() {
  return (
    <div className="brand">
      <div className="brand-mark">F</div>
      <div>
        <strong>FinSight</strong>
        <span>Intelligence</span>
      </div>
    </div>
  );
}

function Login({ onLogin }) {
  const [identifier, setIdentifier] = useState("analyst@finsight.local");
  const [password, setPassword] = useState("FinSightAnalyst!2026");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  async function submit(event) {
    event.preventEvent?.();
    event.preventDefault();
    setLoading(true);
    setError("");
    try {
      const data = await api("/auth/login", "", {
        method: "POST",
        body: JSON.stringify({ identifier, password }),
      });
      onLogin(data.access_token, data.user);
    } catch (err) {
      setError("Unable to sign in. Verify the demo credentials.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <main className="login-page">
      <section className="login-story">
        <Logo />
        <div>
          <span className="eyebrow">Financial intelligence</span>
          <h1>Know every movement.<br />Act on every signal.</h1>
          <p>Unified transaction intelligence, fraud monitoring, and payment reconciliation.</p>
        </div>
      </section>
      <section className="login-panel">
        <form className="login-card" onSubmit={submit}>
          <span className="eyebrow">Secure portal</span>
          <h2>Welcome back</h2>
          <label>Email or username
            <input value={identifier} onChange={(event) => setIdentifier(event.target.value)} />
          </label>
          <label>Password
            <input type="password" value={password} onChange={(event) => setPassword(event.target.value)} />
          </label>
          {error && <div className="error">{error}</div>}
          <button type="submit" disabled={loading}>{loading ? "Signing in..." : "Sign in to FinSight"}</button>
          <small>Demo account: analyst@finsight.local</small>
        </form>
      </section>
    </main>
  );
}

const navItems = [
  ["Overview", "grid"],
  ["Transactions", "transactions"],
  ["Customers", "customers"],
  ["Fraud intelligence", "fraud"],
  ["Reconciliation", "reconciliation"],
  ["Investigations", "investigations"],
];

function Sidebar({ active, setActive, user, logout }) {
  return (
    <aside className="sidebar">
      <Logo />
      <nav>
        {navItems.map(([label, key]) => (
          <button key={key} className={active === key ? "active" : ""} onClick={() => setActive(key)}>
            <span className={`nav-icon ${key}`} />
            {label}
          </button>
        ))}
      </nav>
      <button className="profile" onClick={logout}>
        <div className="avatar">{user.full_name?.slice(0, 1) || "A"}</div>
        <div><strong>{user.full_name}</strong><span>{user.role_name}</span></div>
      </button>
    </aside>
  );
}

function Metric({ label, value, change, tone }) {
  return (
    <article className="metric">
      <div className={`metric-icon ${tone}`} />
      <div><span>{label}</span><strong>{value}</strong></div>
      {change && <small className={tone === "red" ? "negative" : "positive"}>{change}</small>}
    </article>
  );
}

function DataTable({ columns, rows }) {
  return (
    <div className="table-wrap">
      <table>
        <thead><tr>{columns.map((column) => <th key={column}>{column}</th>)}</tr></thead>
        <tbody>
          {rows.map((row, index) => (
            <tr key={row.id || index}>
              {columns.map((column) => <td key={column}>{row[column] ?? "-"}</td>)}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

function Dashboard({ token }) {
  const [dashboard, setDashboard] = useState(null);
  const [forecast, setForecast] = useState(null);
  const [transactions, setTransactions] = useState([]);
  const [error, setError] = useState("");

  useEffect(() => {
    Promise.all([
      api("/analytics/dashboard", token),
      api("/analytics/forecast?horizon_months=6", token),
      api("/transactions?page_size=8", token),
    ]).then(([dash, cashflow, tx]) => {
      setDashboard(dash);
      setForecast(cashflow);
      setTransactions(tx.items);
    }).catch((err) => setError(err.message));
  }, [token]);

  const chartData = useMemo(() => {
    if (!forecast) return [];
    return [
      ...forecast.actuals.map((item) => ({ month: item.month, actual: item.net_cash_flow })),
      ...forecast.predictions.map((item) => ({ month: item.month, forecast: item.predicted_net_cash_flow })),
    ];
  }, [forecast]);

  if (error) return <div className="error page-error">{error}</div>;
  if (!dashboard) return <div className="loading">Loading financial intelligence...</div>;

  return (
    <>
      <header className="page-header">
        <div><span className="eyebrow">Executive overview</span><h1>Good morning</h1></div>
        <button className="primary">Generate report</button>
      </header>
      <section className="metrics-grid">
        <Metric label="Transaction volume" value={formatCurrency(dashboard.total_transaction_volume_usd)} change="+12.4%" tone="blue" />
        <Metric label="Net cash flow" value={formatCurrency(dashboard.net_cash_flow_usd)} change="+8.1%" tone="green" />
        <Metric label="Suspicious activity" value={dashboard.suspicious_transaction_count} change="Requires review" tone="yellow" />
        <Metric label="High risk" value={dashboard.high_risk_transaction_count} change="Flagged" tone="red" />
      </section>
      <section className="dashboard-grid">
        <article className="panel cashflow">
          <div className="panel-header"><div><span>Cash flow</span><h3>Actual & forecast</h3></div><small>USD</small></div>
          <div className="chart">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={chartData}>
                <defs>
                  <linearGradient id="colorActual" x1="0" y1="0" x2="0" y2="1"><stop offset="5%" stopColor="#0D2746" stopOpacity={0.25}/><stop offset="95%" stopColor="#0D2746" stopOpacity={0}/></linearGradient>
                </defs>
                <CartesianGrid strokeDasharray="3 3" vertical={false} />
                <XAxis dataKey="month" tick={{ fontSize: 12 }} />
                <YAxis tickFormatter={(value) => `$${value / 1000}k`} tick={{ fontSize: 12 }} />
                <Tooltip formatter={(value) => formatCurrency(value)} />
                <Area type="monotone" dataKey="actual" stroke="#0D2746" fill="url(#colorActual)" strokeWidth={3} />
                <Area type="monotone" dataKey="forecast" stroke="#F2B705" fill="transparent" strokeWidth={3} strokeDasharray="5 5" />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        </article>
        <article className="panel activity">
          <div className="panel-header"><div><span>Operations</span><h3>Live activity</h3></div></div>
          <div className="activity-list">
            <div><span className="status-dot red" /><p><strong>Critical fraud review</strong><small>12 suspicious transactions</small></p></div>
            <div><span className="status-dot yellow" /><p><strong>Reconciliation pending</strong><small>Review unmatched payments</small></p></div>
            <div><span className="status-dot green" /><p><strong>Model operational</strong><small>Fraud score engine available</small></p></div>
          </div>
        </article>
      </section>
      <section className="panel recent">
        <div className="panel-header"><div><span>Transactions</span><h3>Recent activity</h3></div></div>
        <DataTable
          columns={["transaction_ref", "customer_name", "merchant_name", "amount_usd", "status", "risk"]}
          rows={transactions.map((tx) => ({
            ...tx,
            amount_usd: formatCurrency(tx.amount_usd),
            risk: tx.risk_score?.risk_level || "pending",
          }))}
        />
      </section>
    </>
  );
}

function SimpleModule({ title, subtitle, token, path, columns }) {
  const [data, setData] = useState([]);
  const [error, setError] = useState("");
  useEffect(() => {
    api(path, token).then((result) => setData(Array.isArray(result) ? result : result.items || []))
      .catch((err) => setError(err.message));
  }, [path, token]);
  return (
    <>
      <header className="page-header"><div><span className="eyebrow">{subtitle}</span><h1>{title}</h1></div></header>
      {error && <div className="error page-error">{error}</div>}
      <section className="panel recent"><DataTable columns={columns} rows={data} /></section>
    </>
  );
}

export default function App() {
  const [token, setToken] = useState(localStorage.getItem("finsight_token"));
  const [user, setUser] = useState(JSON.parse(localStorage.getItem("finsight_user") || "null"));
  const [active, setActive] = useState("grid");

  function login(nextToken, nextUser) {
    localStorage.setItem("finsight_token", nextToken);
    localStorage.setItem("finsight_user", JSON.stringify(nextUser));
    setToken(nextToken);
    setUser(nextUser);
  }

  function logout() {
    localStorage.clear();
    setToken(null);
    setUser(null);
  }

  if (!token) return <Login onLogin={login} />;

  return (
    <div className="app-shell">
      <Sidebar active={active} setActive={setActive} user={user} logout={logout} />
      <main className="content">
        {active === "grid" && <Dashboard token={token} />}
        {active === "transactions" && <SimpleModule title="Transactions" subtitle="Payment monitoring" token={token} path="/transactions?page_size=100" columns={["transaction_ref", "customer_name", "merchant_name", "amount_usd", "status"]} />}
        {active === "customers" && <SimpleModule title="Customer profiles" subtitle="Customer 360" token={token} path="/customers?page_size=100" columns={["customer_code", "full_name", "segment", "country", "risk_tier", "account_balance_usd"]} />}
        {active === "fraud" && <SimpleModule title="Fraud intelligence" subtitle="Model and monitoring" token={token} path="/fraud/predictions?limit=100" columns={["transaction_id", "fraud_probability", "predicted_label", "threshold_used"]} />}
        {active === "reconciliation" && <SimpleModule title="Reconciliation" subtitle="Payment matching" token={token} path="/reconciliation/payments" columns={["external_payment_id", "transaction_ref", "gateway_name", "amount_usd", "settlement_status"]} />}
        {active === "investigations" && <SimpleModule title="Investigations" subtitle="Case management" token={token} path="/investigations" columns={["case_number", "title", "priority", "status", "customer_id"]} />}
      </main>
    </div>
  );
}
