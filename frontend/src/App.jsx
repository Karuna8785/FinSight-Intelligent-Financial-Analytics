import { useMemo, useState } from "react";
import { CommandPalette, ErrorBoundary, Icon, ToastStack } from "./components";
import { AlertStreamProvider, useAlertStream } from "./context/AlertStreamContext";
import { AuthProvider, useAuth } from "./context/AuthContext";
import { useKeyboardShortcuts } from "./hooks/useKeyboardShortcuts";
import {
  ComplianceAdminPage,
  CustomersPage,
  DashboardPage,
  ExpenseForecastPage,
  FraudIntelligencePage,
  InvestigationsPage,
  LoginPage,
  PlatformOpsPage,
  ReconciliationPage,
  TransactionsPage,
} from "./pages";

const NAV_ITEMS = [
  ["Overview", "grid", "grid"],
  ["Transactions", "transactions", "transactions"],
  ["Customers", "customers", "customers"],
  ["Fraud intelligence", "fraud", "fraud"],
  ["Expense & forecast", "analytics", "analytics"],
  ["Reconciliation", "reconciliation", "reconciliation"],
  ["Investigations", "investigations", "investigations"],
  ["Reports & compliance", "compliance", "reports"],
  ["Platform ops & rules", "ops", "audit"],
];

function Sidebar({ active, setActive, user, logout, openAlertsCount, onOpenPalette }) {
  return (
    <aside className="sidebar">
      <div className="brand">
        <div className="brand-mark">F</div>
        <div>
          <strong>FinSight</strong>
          <span>Intelligence</span>
        </div>
      </div>

      <button
        type="button"
        className="fs-sidebar-cmd"
        onClick={onOpenPalette}
        aria-label="Open command palette"
      >
        <Icon name="search" size={14} />
        <span>Quick jump...</span>
        <kbd>Ctrl+K</kbd>
      </button>

      <nav aria-label="Main navigation">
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

function AppShell() {
  const { isAuthenticated, user, logout } = useAuth();
  const { openAlertsCount } = useAlertStream();
  const [active, setActive] = useState("grid");
  const [paletteOpen, setPaletteOpen] = useState(false);

  const commands = useMemo(
    () => [
      ...NAV_ITEMS.map(([label, key]) => ({
        id: `nav-${key}`,
        label: `Go to ${label}`,
        category: "Navigation",
        action: () => setActive(key),
      })),
      {
        id: "action-logout",
        label: "Sign out of FinSight",
        category: "Session",
        action: logout,
      },
    ],
    [logout]
  );

  useKeyboardShortcuts(
    useMemo(
      () => ({
        onCommandPalette: () => setPaletteOpen((prev) => !prev),
        onEscape: () => setPaletteOpen(false),
      }),
      []
    )
  );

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
        onOpenPalette={() => setPaletteOpen(true)}
      />
      <main className="content">
        <ErrorBoundary key={active}>
          {active === "grid" && <DashboardPage onNavigate={setActive} />}
          {active === "transactions" && <TransactionsPage />}
          {active === "customers" && <CustomersPage />}
          {active === "fraud" && <FraudIntelligencePage />}
          {active === "analytics" && <ExpenseForecastPage />}
          {active === "reconciliation" && <ReconciliationPage />}
          {active === "investigations" && <InvestigationsPage />}
          {active === "compliance" && <ComplianceAdminPage />}
          {active === "ops" && <PlatformOpsPage />}
        </ErrorBoundary>
      </main>
      <CommandPalette
        open={paletteOpen}
        onClose={() => setPaletteOpen(false)}
        commands={commands}
      />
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
