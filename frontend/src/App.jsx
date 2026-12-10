import { useEffect, useState } from "react";
import { apiRequest } from "./api/client";
import { DataTable, ErrorBoundary, Icon, ToastStack } from "./components";
import { AlertStreamProvider, useAlertStream } from "./context/AlertStreamContext";
import { AuthProvider, useAuth } from "./context/AuthContext";
import { DashboardPage } from "./pages/DashboardPage";
import { LoginPage } from "./pages/LoginPage";
import { TransactionsPage } from "./pages/TransactionsPage";

const NAV_ITEMS = [
  ["Overview", "grid", "grid"],
  ["Transactions", "transactions", "transactions"],
  ["Customers", "customers", "customers"],
  ["Fraud intelligence", "fraud", "fraud"],
  ["Reconciliation", "reconciliation", "reconciliation"],
  ["Investigations", "investigations", "investigations"],
];

function Sidebar({ active, setActive, user, logout, openAlertsCount }) {
  return (
    <aside className="sidebar">
      <div className="brand">
        <div className="brand-mark">F</div>
        <div>
          <strong>FinSight</strong>
          <span>Intelligence</span>
        </div>
      </div>
      <nav>
        {NAV_ITEMS.map(([label, key, iconName]) => (
          <button
            key={key}
            type="button"
            className={active === key ? "active" : ""}
            onClick={() => setActive(key)}
          >
            <Icon name={iconName} size={16} />
            <span>{label}</span>
            {key === "investigations" && openAlertsCount > 0 && (
              <span className="fs-tab__badge" style={{ marginLeft: "auto" }}>
                {openAlertsCount}
              </span>
            )}
          </button>
        ))}
      </nav>
      <button type="button" className="profile" onClick={logout} title="Sign out">
        <div className="avatar">{user?.full_name?.slice(0, 1) || "A"}</div>
        <div>
          <strong>{user?.full_name || "Analyst"}</strong>
          <span>{user?.role_name || "user"} • Sign out</span>
        </div>
      </button>
    </aside>
  );
}

function SimpleModule({ title, subtitle, token, path, columns }) {
  const [data, setData] = useState([]);
  const [error, setError] = useState("");
  useEffect(() => {
    apiRequest(path, { token })
      .then((result) => setData(Array.isArray(result) ? result : result.items || []))
      .catch((err) => setError(err.message));
  }, [path, token]);

  return (
    <div className="fs-page">
      <header className="page-header">
        <div>
          <span className="eyebrow">{subtitle}</span>
          <h1>{title}</h1>
        </div>
      </header>
      {error && <div className="error page-error">{error}</div>}
      <section className="panel recent">
        <DataTable columns={columns} rows={data} />
      </section>
    </div>
  );
}

function AppShell() {
  const { isAuthenticated, token, user, logout } = useAuth();
  const { openAlertsCount } = useAlertStream();
  const [active, setActive] = useState("grid");

  if (!isAuthenticated) {
    return <LoginPage />;
  }

  return (
    <div className="app-shell">
      <Sidebar
        active={active}
        setActive={setActive}
        user={user}
        logout={logout}
        openAlertsCount={openAlertsCount}
      />
      <main className="content">
        <ErrorBoundary key={active}>
          {active === "grid" && <DashboardPage onNavigate={setActive} />}
          {active === "transactions" && <TransactionsPage />}
          {active === "customers" && (
            <SimpleModule
              title="Customer profiles"
              subtitle="Customer 360"
              token={token}
              path="/customers?page_size=100"
              columns={[
                "customer_code",
                "full_name",
                "segment",
                "country",
                "risk_tier",
                "account_balance_usd",
              ]}
            />
          )}
          {active === "fraud" && (
            <SimpleModule
              title="Fraud intelligence"
              subtitle="Model and monitoring"
              token={token}
              path="/fraud/predictions?limit=100"
              columns={[
                "transaction_id",
                "fraud_probability",
                "predicted_label",
                "threshold_used",
              ]}
            />
          )}
          {active === "reconciliation" && (
            <SimpleModule
              title="Reconciliation"
              subtitle="Payment matching"
              token={token}
              path="/reconciliation/payments"
              columns={[
                "external_payment_id",
                "transaction_ref",
                "gateway_name",
                "amount_usd",
                "settlement_status",
              ]}
            />
          )}
          {active === "investigations" && (
            <SimpleModule
              title="Investigations"
              subtitle="Case management"
              token={token}
              path="/investigations"
              columns={["case_number", "title", "priority", "status", "customer_id"]}
            />
          )}
        </ErrorBoundary>
      </main>
      <ToastStack />
    </div>
  );
}

export default function App() {
  return (
    <AuthProvider>
      <AlertStreamProvider>
        <AppShell />
      </AlertStreamProvider>
    </AuthProvider>
  );
}
