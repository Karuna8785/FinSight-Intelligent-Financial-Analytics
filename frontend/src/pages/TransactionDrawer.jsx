import { useState } from "react";
import { fraudApi, governanceApi, transactionsApi } from "../api/endpoints";
import { Drawer, JsonViewer, StatusBadge } from "../components";
import { useAlertStream } from "../context/AlertStreamContext";
import { useAuth } from "../context/AuthContext";
import {
  TRANSACTION_STATUSES,
  formatCurrency,
  formatDateTime,
  formatPercent,
  titleCase,
} from "../utils/formatters";

/**
 * Slide-over transaction inspector with ML fraud scoring, status controls, and case escalation.
 */
export function TransactionDrawer({ transaction, open, onClose, onUpdated }) {
  const { token, canWrite } = useAuth();
  const { pushToast } = useAlertStream();
  const [scoring, setScoring] = useState(false);
  const [updatingStatus, setUpdatingStatus] = useState(false);
  const [mlResult, setMlResult] = useState(null);
  const [escalating, setEscalating] = useState(false);
  const [nextStatus, setNextStatus] = useState(transaction?.status || "completed");

  if (!transaction) {
    return null;
  }

  async function runMlScoring() {
    setScoring(true);
    try {
      const result = await fraudApi.predictTransaction(token, transaction.id, 0.5);
      setMlResult(result);
      pushToast({
        title: "ML fraud score computed",
        message: `${transaction.transaction_ref}: ${formatPercent(result.fraud_probability, 1)} (${result.risk_level})`,
        tone: result.risk_level === "high" || result.risk_level === "critical" ? "red" : "green",
      });
      onUpdated?.();
    } catch (err) {
      pushToast({ title: "Scoring failed", message: err.message, tone: "red" });
    } finally {
      setScoring(false);
    }
  }

  async function handleStatusUpdate(statusValue, isSuspicious) {
    setUpdatingStatus(true);
    try {
      await transactionsApi.updateStatus(token, transaction.id, {
        status: statusValue,
        is_suspicious: isSuspicious,
      });
      pushToast({
        title: "Transaction updated",
        message: `${transaction.transaction_ref} set to ${statusValue}.`,
        tone: "green",
      });
      onUpdated?.();
    } catch (err) {
      pushToast({ title: "Update failed", message: err.message, tone: "red" });
    } finally {
      setUpdatingStatus(false);
    }
  }

  async function escalateToInvestigation() {
    setEscalating(true);
    try {
      const created = await governanceApi.createInvestigation(token, {
        transaction_id: transaction.id,
        customer_id: transaction.customer_id,
        title: `Review ${transaction.transaction_ref} - ${transaction.merchant_name}`,
        priority: transaction.risk_score?.risk_level === "critical" ? "critical" : "high",
        evidence_refs: [transaction.transaction_ref],
      });
      pushToast({
        title: "Investigation opened",
        message: `Case ${created.case_number} created for ${transaction.transaction_ref}.`,
        tone: "yellow",
      });
      onUpdated?.();
    } catch (err) {
      pushToast({ title: "Could not open case", message: err.message, tone: "red" });
    } finally {
      setEscalating(false);
    }
  }

  const risk = transaction.risk_score;

  return (
    <Drawer
      open={open}
      onClose={onClose}
      subtitle="Transaction inspector"
      title={transaction.transaction_ref}
      width="lg"
      headerExtra={<StatusBadge value={transaction.status} />}
    >
      <div className="fs-drawer-section">
        <div className="fs-kv-grid">
          <div>
            <span>Customer</span>
            <strong>{transaction.customer_name || `Customer #${transaction.customer_id}`}</strong>
          </div>
          <div>
            <span>Merchant</span>
            <strong>
              {transaction.merchant_name} ({titleCase(transaction.merchant_category)})
            </strong>
          </div>
          <div>
            <span>Amount (USD)</span>
            <strong>{formatCurrency(transaction.amount_usd, "USD", 2)}</strong>
          </div>
          <div>
            <span>Original Amount</span>
            <strong>
              {formatCurrency(transaction.original_amount, transaction.original_currency, 2)}{" "}
              <small className="fs-muted">
                @ {transaction.simulated_fx_rate} {transaction.is_simulated_rate ? "(Sim FX)" : ""}
              </small>
            </strong>
          </div>
          <div>
            <span>Channel &amp; Country</span>
            <strong>
              {titleCase(transaction.channel)} • {transaction.country}
            </strong>
          </div>
          <div>
            <span>Direction &amp; Time</span>
            <strong>
              {titleCase(transaction.direction)} • {formatDateTime(transaction.transaction_time)}
            </strong>
          </div>
        </div>
      </div>

      <div className="fs-drawer-section">
        <div className="fs-section-head">
          <h4>Risk &amp; Fraud Intelligence</h4>
          {risk && <StatusBadge value={risk.risk_level} />}
        </div>
        {risk ? (
          <>
            <div className="fs-kv-grid">
              <div>
                <span>Composite Risk Score</span>
                <strong>{risk.numeric_score.toFixed(1)} / 100</strong>
              </div>
              <div>
                <span>Rule Engine Component</span>
                <strong>{risk.rule_score.toFixed(1)}</strong>
              </div>
              <div>
                <span>ML Component</span>
                <strong>{risk.ml_component_score.toFixed(1)}</strong>
              </div>
              <div>
                <span>Suspicious Flag</span>
                <strong>{transaction.is_suspicious ? "Flagged Suspicious" : "Clear"}</strong>
              </div>
            </div>
            {Array.isArray(risk.indicators_json) && risk.indicators_json.length > 0 && (
              <div className="fs-pill-list">
                {risk.indicators_json.map((ind) => (
                  <span key={ind} className="fs-indicator-chip">
                    {titleCase(ind)}
                  </span>
                ))}
              </div>
            )}
          </>
        ) : (
          <p className="fs-muted">No risk score stored yet for this transaction.</p>
        )}

        {mlResult && (
          <div className="fs-ml-box">
            <div className="fs-section-head">
              <strong>
                ML Classifier ({mlResult.algorithm} • {mlResult.model_version_tag})
              </strong>
              <StatusBadge value={mlResult.risk_level} />
            </div>
            <p className="fs-muted">
              Fraud Probability: <strong>{formatPercent(mlResult.fraud_probability, 2)}</strong> •
              Prediction: <strong>{titleCase(mlResult.predicted_label)}</strong>
            </p>
            <JsonViewer title="Top feature drivers" data={mlResult.top_drivers} />
          </div>
        )}
      </div>

      {canWrite && (
        <div className="fs-drawer-section">
          <h4>Analyst Actions</h4>
          <div className="fs-action-row">
            <button
              type="button"
              className="fs-btn fs-btn--navy"
              onClick={runMlScoring}
              disabled={scoring}
            >
              {scoring ? "Scoring..." : "Run ML Fraud Score"}
            </button>
            <button
              type="button"
              className="fs-btn fs-btn--primary"
              onClick={escalateToInvestigation}
              disabled={escalating}
            >
              {escalating ? "Creating case..." : "Open Investigation Case"}
            </button>
            <button
              type="button"
              className="fs-btn fs-btn--ghost"
              onClick={() => handleStatusUpdate(transaction.status, !transaction.is_suspicious)}
              disabled={updatingStatus}
            >
              {transaction.is_suspicious ? "Clear Suspicious Flag" : "Mark Suspicious"}
            </button>
          </div>

          <div className="fs-inline-status">
            <select
              value={nextStatus}
              onChange={(e) => setNextStatus(e.target.value)}
              aria-label="Update transaction status"
            >
              {TRANSACTION_STATUSES.map((st) => (
                <option key={st} value={st}>
                  {titleCase(st)}
                </option>
              ))}
            </select>
            <button
              type="button"
              className="fs-btn fs-btn--ghost fs-btn--sm"
              onClick={() => handleStatusUpdate(nextStatus, transaction.is_suspicious)}
              disabled={updatingStatus}
            >
              Apply Status
            </button>
          </div>
        </div>
      )}
    </Drawer>
  );
}
