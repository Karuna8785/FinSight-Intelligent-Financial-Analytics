import { useState } from "react";
import { useAuth } from "../context/AuthContext";
import {
  hasValidationErrors,
  validateLoginForm,
  validateRegisterForm,
} from "../utils/validators";

const DEMO_ACCOUNTS = [
  { label: "Analyst", identifier: "analyst@finsight.local", password: "FinSightAnalyst!2026" },
  { label: "Admin", identifier: "admin@finsight.local", password: "FinSightAdmin!2026" },
  { label: "Auditor", identifier: "auditor@finsight.local", password: "FinSightAuditor!2026" },
];

export function LoginPage() {
  const { login, register } = useAuth();
  const [mode, setMode] = useState("login");
  const [identifier, setIdentifier] = useState("analyst@finsight.local");
  const [password, setPassword] = useState("FinSightAnalyst!2026");

  const [regEmail, setRegEmail] = useState("");
  const [regUsername, setRegUsername] = useState("");
  const [regFullName, setRegFullName] = useState("");
  const [regDepartment, setRegDepartment] = useState("Risk & Compliance");
  const [regPassword, setRegPassword] = useState("");

  const [fieldErrors, setFieldErrors] = useState({});
  const [serverError, setServerError] = useState("");
  const [successMsg, setSuccessMsg] = useState("");
  const [loading, setLoading] = useState(false);

  async function handleLoginSubmit(event) {
    event.preventDefault();
    const errors = validateLoginForm({ identifier, password });
    setFieldErrors(errors);
    if (hasValidationErrors(errors)) {
      return;
    }

    setLoading(true);
    setServerError("");
    setSuccessMsg("");
    try {
      await login(identifier, password);
    } catch (err) {
      setServerError(err?.message || "Unable to sign in. Verify your credentials.");
    } finally {
      setLoading(false);
    }
  }

  async function handleRegisterSubmit(event) {
    event.preventDefault();
    const payload = {
      email: regEmail.trim(),
      username: regUsername.trim(),
      full_name: regFullName.trim(),
      department: regDepartment.trim() || "Operations",
      password: regPassword,
    };
    const errors = validateRegisterForm(payload);
    setFieldErrors(errors);
    if (hasValidationErrors(errors)) {
      return;
    }

    setLoading(true);
    setServerError("");
    try {
      await register(payload);
      setSuccessMsg("Account created! Sign in with your new credentials.");
      setIdentifier(payload.email);
      setPassword("");
      setMode("login");
    } catch (err) {
      setServerError(err?.message || "Unable to register account.");
    } finally {
      setLoading(false);
    }
  }

  function applyDemo(account) {
    setIdentifier(account.identifier);
    setPassword(account.password);
    setFieldErrors({});
    setServerError("");
  }

  return (
    <main className="login-page">
      <section className="login-story">
        <div className="brand">
          <div className="brand-mark">F</div>
          <div>
            <strong>FinSight</strong>
            <span>Intelligence</span>
          </div>
        </div>
        <div>
          <span className="eyebrow">Enterprise financial intelligence</span>
          <h1>
            Know every movement.
            <br />
            Act on every signal.
          </h1>
          <p>
            Unified payment monitoring, AI/ML fraud scoring, automated settlement
            reconciliation, and tamper-evident compliance investigations.
          </p>
          <div className="fs-login-highlights">
            <div>
              <strong>Real-time scoring</strong>
              <span>Rules + XGBoost / Random Forest</span>
            </div>
            <div>
              <strong>Multi-currency</strong>
              <span>Simulated FX analytics &amp; risk controls</span>
            </div>
            <div>
              <strong>Audit governance</strong>
              <span>Immutable trail &amp; SAR CSV exports</span>
            </div>
          </div>
        </div>
      </section>

      <section className="login-panel">
        <div className="login-card">
          <div className="fs-auth-switch">
            <button
              type="button"
              className={mode === "login" ? "is-active" : ""}
              onClick={() => {
                setMode("login");
                setFieldErrors({});
                setServerError("");
              }}
            >
              Sign in
            </button>
            <button
              type="button"
              className={mode === "register" ? "is-active" : ""}
              onClick={() => {
                setMode("register");
                setFieldErrors({});
                setServerError("");
              }}
            >
              Create account
            </button>
          </div>

          {mode === "login" ? (
            <form onSubmit={handleLoginSubmit} className="fs-auth-form">
              <span className="eyebrow">Secure portal</span>
              <h2>Welcome back</h2>

              <label>
                Email or username
                <input
                  value={identifier}
                  onChange={(e) => setIdentifier(e.target.value)}
                  autoComplete="username"
                />
                {fieldErrors.identifier && (
                  <span className="fs-field-error">{fieldErrors.identifier}</span>
                )}
              </label>

              <label>
                Password
                <input
                  type="password"
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  autoComplete="current-password"
                />
                {fieldErrors.password && (
                  <span className="fs-field-error">{fieldErrors.password}</span>
                )}
              </label>

              {successMsg && <div className="fs-success-banner">{successMsg}</div>}
              {serverError && <div className="error">{serverError}</div>}

              <button type="submit" disabled={loading}>
                {loading ? "Signing in..." : "Sign in to FinSight"}
              </button>

              <div className="fs-demo-pills">
                <span>Quick demo fill:</span>
                {DEMO_ACCOUNTS.map((acc) => (
                  <button
                    key={acc.label}
                    type="button"
                    className="fs-btn fs-btn--ghost fs-btn--sm"
                    onClick={() => applyDemo(acc)}
                  >
                    {acc.label}
                  </button>
                ))}
              </div>
            </form>
          ) : (
            <form onSubmit={handleRegisterSubmit} className="fs-auth-form">
              <span className="eyebrow">New analyst seat</span>
              <h2>Register</h2>

              <label>
                Full name
                <input value={regFullName} onChange={(e) => setRegFullName(e.target.value)} />
                {fieldErrors.full_name && (
                  <span className="fs-field-error">{fieldErrors.full_name}</span>
                )}
              </label>

              <label>
                Work email
                <input
                  type="email"
                  value={regEmail}
                  onChange={(e) => setRegEmail(e.target.value)}
                />
                {fieldErrors.email && <span className="fs-field-error">{fieldErrors.email}</span>}
              </label>

              <label>
                Username
                <input value={regUsername} onChange={(e) => setRegUsername(e.target.value)} />
                {fieldErrors.username && (
                  <span className="fs-field-error">{fieldErrors.username}</span>
                )}
              </label>

              <label>
                Department
                <input value={regDepartment} onChange={(e) => setRegDepartment(e.target.value)} />
              </label>

              <label>
                Password (min 8 chars)
                <input
                  type="password"
                  value={regPassword}
                  onChange={(e) => setRegPassword(e.target.value)}
                />
                {fieldErrors.password && (
                  <span className="fs-field-error">{fieldErrors.password}</span>
                )}
              </label>

              {serverError && <div className="error">{serverError}</div>}

              <button type="submit" disabled={loading}>
                {loading ? "Creating account..." : "Create FinSight account"}
              </button>
            </form>
          )}
        </div>
      </section>
    </main>
  );
}
