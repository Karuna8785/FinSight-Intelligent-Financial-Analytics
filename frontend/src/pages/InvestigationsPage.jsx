import { useMemo, useState } from "react";
import { governanceApi } from "../api/endpoints";
import {
  DataTable,
  Drawer,
  FilterBar,
  Modal,
  StatusBadge,
  Tabs,
} from "../components";
import { useAlertStream } from "../context/AlertStreamContext";
import { useAuth } from "../context/AuthContext";
import { useApiQuery } from "../hooks/useApiQuery";
import {
  ALERT_SEVERITIES,
  INVESTIGATION_PRIORITIES,
  INVESTIGATION_STATUSES,
  formatDateTime,
  titleCase,
} from "../utils/formatters";
import {
  hasValidationErrors,
  validateAlertCreate,
  validateInvestigationCreate,
} from "../utils/validators";

const KANBAN_COLUMNS = ["open", "in_review", "pending_evidence", "escalated", "resolved"];

export function InvestigationsPage() {
  const { token, canWrite } = useAuth();
  const { alerts, acknowledgeAlert, refreshAlerts, pushToast } = useAlertStream();
  const [activeTab, setActiveTab] = useState("cases");
  const [viewMode, setViewMode] = useState("table");

  const [caseStatusFilter, setCaseStatusFilter] = useState("");
  const [casePriorityFilter, setCasePriorityFilter] = useState("");
  const [alertStatusFilter, setAlertStatusFilter] = useState("");
  const [alertSeverityFilter, setAlertSeverityFilter] = useState("");

  const [selectedCase, setSelectedCase] = useState(null);
  const [noteText, setNoteText] = useState("");
  const [evidenceRef, setEvidenceRef] = useState("");
  const [addingNote, setAddingNote] = useState(false);

  const [createCaseOpen, setCreateCaseOpen] = useState(false);
  const [caseForm, setCaseForm] = useState({
    transaction_id: "1",
    customer_id: "1",
    title: "",
    priority: "high",
    description: "Escalated suspicious activity review",
  });
  const [caseErrors, setCaseErrors] = useState({});
  const [creatingCase, setCreatingCase] = useState(false);

  const [createAlertOpen, setCreateAlertOpen] = useState(false);
  const [alertForm, setAlertForm] = useState({
    transaction_id: "1",
    severity: "high",
    title: "",
    message: "",
  });
  const [alertErrors, setAlertErrors] = useState({});
  const [creatingAlert, setCreatingAlert] = useState(false);

  const casesQuery = useApiQuery(
    () =>
      governanceApi.listInvestigations(token, {
        status: caseStatusFilter,
        priority: casePriorityFilter,
      }),
    [token, caseStatusFilter, casePriorityFilter]
  );

  const cases = casesQuery.data || [];

  const filteredAlerts = useMemo(
    () =>
      alerts.filter((a) => {
        if (alertStatusFilter && a.status !== alertStatusFilter) return false;
        if (alertSeverityFilter && a.severity !== alertSeverityFilter) return false;
        return true;
      }),
    [alerts, alertStatusFilter, alertSeverityFilter]
  );

  async function handleCreateCase(event) {
    event.preventDefault();
    const errors = validateInvestigationCreate({
      title: caseForm.title,
      description: caseForm.description,
    });
    setCaseErrors(errors);
    if (hasValidationErrors(errors)) return;

    setCreatingCase(true);
    try {
      const created = await governanceApi.createInvestigation(token, {
        transaction_id: Number(caseForm.transaction_id),
        customer_id: Number(caseForm.customer_id),
        title: caseForm.title.trim(),
        priority: caseForm.priority,
        evidence_refs: [],
      });
      pushToast({
        title: "Investigation created",
        message: `Opened ${created.case_number}.`,
        tone: "green",
      });
      setCreateCaseOpen(false);
      casesQuery.refetch({ silent: true });
    } catch (err) {
      pushToast({ title: "Creation failed", message: err.message, tone: "red" });
    } finally {
      setCreatingCase(false);
    }
  }

  async function handleCasePatch(caseId, patch) {
    try {
      const updated = await governanceApi.updateInvestigation(token, caseId, patch);
      setSelectedCase(updated);
      casesQuery.refetch({ silent: true });
      pushToast({
        title: "Case updated",
        message: `${updated.case_number} updated.`,
        tone: "green",
      });
    } catch (err) {
      pushToast({ title: "Update failed", message: err.message, tone: "red" });
    }
  }

  async function handleAddNote(event) {
    event.preventDefault();
    if (!noteText.trim() || !selectedCase) return;
    setAddingNote(true);
    try {
      await governanceApi.addInvestigationNote(token, selectedCase.id, {
        note_text: noteText.trim(),
        evidence_ref: evidenceRef.trim(),
      });
      const refreshed = await governanceApi.getInvestigation(token, selectedCase.id);
      setSelectedCase(refreshed);
      setNoteText("");
      setEvidenceRef("");
      casesQuery.refetch({ silent: true });
      pushToast({ title: "Note appended", message: "Analyst note recorded.", tone: "green" });
    } catch (err) {
      pushToast({ title: "Note failed", message: err.message, tone: "red" });
    } finally {
      setAddingNote(false);
    }
  }

  async function handleCreateAlert(event) {
    event.preventDefault();
    const errors = validateAlertCreate(alertForm);
    setAlertErrors(errors);
    if (hasValidationErrors(errors)) return;

    setCreatingAlert(true);
    try {
      await governanceApi.createAlert(token, {
        transaction_id: Number(alertForm.transaction_id),
        severity: alertForm.severity,
        title: alertForm.title.trim(),
        message: alertForm.message.trim(),
      });
      setCreateAlertOpen(false);
      await refreshAlerts();
    } catch (err) {
      pushToast({ title: "Alert creation failed", message: err.message, tone: "red" });
    } finally {
      setCreatingAlert(false);
    }
  }

  return (
    <div className="fs-page">
      <header className="page-header">
        <div>
          <span className="eyebrow">Fraud governance &amp; operations</span>
          <h1>Investigations &amp; Real-Time Alerts</h1>
        </div>
        <div className="fs-header-actions">
          {canWrite && activeTab === "cases" && (
            <button
              type="button"
              className="fs-btn fs-btn--primary"
              onClick={() => {
                setCaseErrors({});
                setCreateCaseOpen(true);
              }}
            >
              + Open Case
            </button>
          )}
          {canWrite && activeTab === "alerts" && (
            <button
              type="button"
              className="fs-btn fs-btn--primary"
              onClick={() => {
                setAlertErrors({});
                setCreateAlertOpen(true);
              }}
            >
              + Broadcast Alert
            </button>
          )}
        </div>
      </header>

      <Tabs
        activeTab={activeTab}
        onChange={setActiveTab}
        tabs={[
          { id: "cases", label: "Investigation Cases", badge: cases.length },
          { id: "alerts", label: "Live Alerts Center", badge: alerts.length },
        ]}
      />

      {activeTab === "cases" ? (
        <section className="panel recent">
          <FilterBar
            onReset={() => {
              setCaseStatusFilter("");
              setCasePriorityFilter("");
            }}
            filters={[
              {
                key: "status",
                label: "Status",
                value: caseStatusFilter,
                options: INVESTIGATION_STATUSES.map((s) => ({ value: s, label: titleCase(s) })),
                onChange: setCaseStatusFilter,
              },
              {
                key: "priority",
                label: "Priority",
                value: casePriorityFilter,
                options: INVESTIGATION_PRIORITIES.map((p) => ({ value: p, label: titleCase(p) })),
                onChange: setCasePriorityFilter,
              },
            ]}
            extra={
              <div className="fs-action-row" style={{ marginTop: 0 }}>
                <button
                  type="button"
                  className={`fs-btn fs-btn--sm ${viewMode === "table" ? "fs-btn--navy" : "fs-btn--ghost"}`}
                  onClick={() => setViewMode("table")}
                >
                  Table View
                </button>
                <button
                  type="button"
                  className={`fs-btn fs-btn--sm ${viewMode === "kanban" ? "fs-btn--navy" : "fs-btn--ghost"}`}
                  onClick={() => setViewMode("kanban")}
                >
                  Kanban Board
                </button>
              </div>
            }
          />

          {viewMode === "table" ? (
            <DataTable
              loading={casesQuery.loading}
              rows={cases}
              exportFilename="finsight-investigations.csv"
              onRowClick={(c) => setSelectedCase(c)}
              columns={[
                { key: "case_number", label: "Case #" },
                { key: "title", label: "Title" },
                { key: "priority", label: "Priority", render: (r) => <StatusBadge value={r.priority} /> },
                { key: "status", label: "Status", render: (r) => <StatusBadge value={r.status} /> },
                { key: "transaction_id", label: "Tx ID", align: "right" },
                { key: "customer_id", label: "Customer ID", align: "right" },
                { key: "notes", label: "Notes", align: "right", render: (r) => r.notes?.length || 0 },
                { key: "created_at", label: "Created", render: (r) => formatDateTime(r.created_at) },
              ]}
            />
          ) : (
            <div className="fs-kanban">
              {KANBAN_COLUMNS.map((col) => {
                const colCases = cases.filter((c) => c.status === col);
                return (
                  <div key={col} className="fs-kanban__col">
                    <div className="fs-kanban__head">
                      <strong>{titleCase(col)}</strong>
                      <span>{colCases.length}</span>
                    </div>
                    <div className="fs-kanban__cards">
                      {colCases.map((c) => (
                        <button
                          key={c.id}
                          type="button"
                          className="fs-kanban__card"
                          onClick={() => setSelectedCase(c)}
                        >
                          <div className="fs-section-head">
                            <small>{c.case_number}</small>
                            <StatusBadge value={c.priority} />
                          </div>
                          <strong>{c.title}</strong>
                          <span>
                            Tx #{c.transaction_id} • {c.notes?.length || 0} notes
                          </span>
                        </button>
                      ))}
                    </div>
                  </div>
                );
              })}
            </div>
          )}
        </section>
      ) : (
        <section className="panel recent">
          <FilterBar
            onReset={() => {
              setAlertStatusFilter("");
              setAlertSeverityFilter("");
            }}
            filters={[
              {
                key: "status",
                label: "Status",
                value: alertStatusFilter,
                options: ["open", "acknowledged", "resolved", "dismissed"].map((s) => ({
                  value: s,
                  label: titleCase(s),
                })),
                onChange: setAlertStatusFilter,
              },
              {
                key: "severity",
                label: "Severity",
                value: alertSeverityFilter,
                options: ALERT_SEVERITIES.map((s) => ({ value: s, label: titleCase(s) })),
                onChange: setAlertSeverityFilter,
              },
            ]}
          />

          <DataTable
            rows={filteredAlerts}
            exportFilename="finsight-alerts.csv"
            columns={[
              { key: "id", label: "ID" },
              { key: "severity", label: "Severity", render: (r) => <StatusBadge value={r.severity} /> },
              { key: "title", label: "Title" },
              { key: "message", label: "Message" },
              { key: "status", label: "Status", render: (r) => <StatusBadge value={r.status} /> },
              { key: "created_at", label: "Created", render: (r) => formatDateTime(r.created_at) },
              {
                key: "actions",
                label: "Actions",
                sortable: false,
                render: (r) =>
                  canWrite && r.status === "open" ? (
                    <div className="fs-action-row" style={{ marginTop: 0 }}>
                      <button
                        type="button"
                        className="fs-btn fs-btn--ghost fs-btn--sm"
                        onClick={(e) => {
                          e.stopPropagation();
                          acknowledgeAlert(r.id, "acknowledged");
                        }}
                      >
                        Acknowledge
                      </button>
                      <button
                        type="button"
                        className="fs-btn fs-btn--navy fs-btn--sm"
                        onClick={(e) => {
                          e.stopPropagation();
                          acknowledgeAlert(r.id, "resolved");
                        }}
                      >
                        Resolve
                      </button>
                    </div>
                  ) : (
                    "-"
                  ),
              },
            ]}
          />
        </section>
      )}

      <Drawer
        open={Boolean(selectedCase)}
        onClose={() => setSelectedCase(null)}
        subtitle={selectedCase?.case_number}
        title={selectedCase?.title || "Investigation Case"}
        width="lg"
        headerExtra={selectedCase && <StatusBadge value={selectedCase.status} />}
      >
        {selectedCase && (
          <div className="fs-stack">
            <div className="fs-kv-grid">
              <div>
                <span>Transaction ID</span>
                <strong>#{selectedCase.transaction_id}</strong>
              </div>
              <div>
                <span>Customer ID</span>
                <strong>#{selectedCase.customer_id}</strong>
              </div>
              <div>
                <span>Priority</span>
                <div style={{ marginTop: 4 }}>
                  <StatusBadge value={selectedCase.priority} />
                </div>
              </div>
              <div>
                <span>Created At</span>
                <strong>{formatDateTime(selectedCase.created_at)}</strong>
              </div>
            </div>

            {canWrite && (
              <div className="fs-drawer-section">
                <h4>Workflow Controls</h4>
                <div className="fs-form-grid">
                  <label className="fs-form-field">
                    Case Status
                    <select
                      value={selectedCase.status}
                      onChange={(e) => handleCasePatch(selectedCase.id, { status: e.target.value })}
                    >
                      {INVESTIGATION_STATUSES.map((s) => (
                        <option key={s} value={s}>
                          {titleCase(s)}
                        </option>
                      ))}
                    </select>
                  </label>
                  <label className="fs-form-field">
                    Priority
                    <select
                      value={selectedCase.priority}
                      onChange={(e) =>
                        handleCasePatch(selectedCase.id, { priority: e.target.value })
                      }
                    >
                      {INVESTIGATION_PRIORITIES.map((p) => (
                        <option key={p} value={p}>
                          {titleCase(p)}
                        </option>
                      ))}
                    </select>
                  </label>
                </div>
              </div>
            )}

            <div className="fs-drawer-section">
              <h4>Analyst Investigation Notes ({selectedCase.notes?.length || 0})</h4>
              <div className="fs-notes-list">
                {(selectedCase.notes || []).map((n) => (
                  <div key={n.id} className="fs-note-card">
                    <p>{n.note_text}</p>
                    <small>
                      {n.evidence_ref ? `Evidence: ${n.evidence_ref} • ` : ""}
                      {formatDateTime(n.created_at)}
                    </small>
                  </div>
                ))}
              </div>
              {canWrite && (
                <form className="fs-stack" style={{ marginTop: 12 }} onSubmit={handleAddNote}>
                  <label className="fs-form-field">
                    Add Note
                    <textarea
                      rows={3}
                      value={noteText}
                      onChange={(e) => setNoteText(e.target.value)}
                      placeholder="Document findings, merchant outreach, or SAR recommendation..."
                    />
                  </label>
                  <label className="fs-form-field">
                    Evidence Reference (optional)
                    <input
                      value={evidenceRef}
                      onChange={(e) => setEvidenceRef(e.target.value)}
                      placeholder="e.g. DOC-KYC-442"
                    />
                  </label>
                  <button type="submit" className="fs-btn fs-btn--primary" disabled={addingNote}>
                    {addingNote ? "Saving note..." : "Append Analyst Note"}
                  </button>
                </form>
              )}
            </div>
          </div>
        )}
      </Drawer>

      <Modal
        open={createCaseOpen}
        onClose={() => setCreateCaseOpen(false)}
        title="Open Investigation Case"
        subtitle="Fraud & compliance case tracking"
      >
        <form id="case-form" className="fs-form-grid" onSubmit={handleCreateCase}>
          <label className="fs-form-field">
            Transaction ID
            <input
              type="number"
              min={1}
              value={caseForm.transaction_id}
              onChange={(e) => setCaseForm({ ...caseForm, transaction_id: e.target.value })}
            />
          </label>
          <label className="fs-form-field">
            Customer ID
            <input
              type="number"
              min={1}
              value={caseForm.customer_id}
              onChange={(e) => setCaseForm({ ...caseForm, customer_id: e.target.value })}
            />
          </label>
          <label className="fs-form-field fs-form-field--full">
            Case Title
            <input
              value={caseForm.title}
              onChange={(e) => setCaseForm({ ...caseForm, title: e.target.value })}
              placeholder="e.g. High-velocity offshore wire pattern"
            />
            {caseErrors.title && <span className="fs-field-error">{caseErrors.title}</span>}
          </label>
          <label className="fs-form-field fs-form-field--full">
            Priority
            <select
              value={caseForm.priority}
              onChange={(e) => setCaseForm({ ...caseForm, priority: e.target.value })}
            >
              {INVESTIGATION_PRIORITIES.map((p) => (
                <option key={p} value={p}>
                  {titleCase(p)}
                </option>
              ))}
            </select>
          </label>
        </form>
        <div className="fs-modal__footer" style={{ paddingInline: 0, paddingBottom: 0, marginTop: 16 }}>
          <button type="button" className="fs-btn fs-btn--ghost" onClick={() => setCreateCaseOpen(false)}>
            Cancel
          </button>
          <button type="submit" form="case-form" className="fs-btn fs-btn--primary" disabled={creatingCase}>
            {creatingCase ? "Creating..." : "Create Case"}
          </button>
        </div>
      </Modal>

      <Modal
        open={createAlertOpen}
        onClose={() => setCreateAlertOpen(false)}
        title="Broadcast Real-Time Alert"
        subtitle="Publishes over WebSocket /ws/alerts"
      >
        <form id="alert-form" className="fs-form-grid" onSubmit={handleCreateAlert}>
          <label className="fs-form-field">
            Transaction ID
            <input
              type="number"
              min={1}
              value={alertForm.transaction_id}
              onChange={(e) => setAlertForm({ ...alertForm, transaction_id: e.target.value })}
            />
          </label>
          <label className="fs-form-field">
            Severity
            <select
              value={alertForm.severity}
              onChange={(e) => setAlertForm({ ...alertForm, severity: e.target.value })}
            >
              {ALERT_SEVERITIES.map((s) => (
                <option key={s} value={s}>
                  {titleCase(s)}
                </option>
              ))}
            </select>
          </label>
          <label className="fs-form-field fs-form-field--full">
            Alert Title
            <input
              value={alertForm.title}
              onChange={(e) => setAlertForm({ ...alertForm, title: e.target.value })}
            />
            {alertErrors.title && <span className="fs-field-error">{alertErrors.title}</span>}
          </label>
          <label className="fs-form-field fs-form-field--full">
            Message
            <textarea
              rows={3}
              value={alertForm.message}
              onChange={(e) => setAlertForm({ ...alertForm, message: e.target.value })}
            />
            {alertErrors.message && <span className="fs-field-error">{alertErrors.message}</span>}
          </label>
        </form>
        <div className="fs-modal__footer" style={{ paddingInline: 0, paddingBottom: 0, marginTop: 16 }}>
          <button type="button" className="fs-btn fs-btn--ghost" onClick={() => setCreateAlertOpen(false)}>
            Cancel
          </button>
          <button type="submit" form="alert-form" className="fs-btn fs-btn--primary" disabled={creatingAlert}>
            {creatingAlert ? "Broadcasting..." : "Send Alert"}
          </button>
        </div>
      </Modal>
    </div>
  );
}
