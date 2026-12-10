import { useState } from "react";
import { auditApi, authApi, governanceApi } from "../api/endpoints";
import {
  DataTable,
  FilterBar,
  JsonViewer,
  MetricCard,
  PaginationBar,
  StatusBadge,
  Tabs,
} from "../components";
import { useAlertStream } from "../context/AlertStreamContext";
import { useAuth } from "../context/AuthContext";
import { useApiQuery } from "../hooks/useApiQuery";
import { usePagination } from "../hooks/usePagination";
import { downloadBlob, formatDateTime, titleCase } from "../utils/formatters";

export function ComplianceAdminPage() {
  const { token, user, isAdmin, canAudit, hasRole, refreshProfile, pushToast: _unused } = useAuth();
  const { pushToast } = useAlertStream();
  const [activeTab, setActiveTab] = useState("reports");
  const [exportingCsv, setExportingCsv] = useState(false);

  const [auditAction, setAuditAction] = useState("");
  const [auditResource, setAuditResource] = useState("");
  const [auditActor, setAuditActor] = useState("");
  const { page, pageSize, setPage, setPageSize, resetPage } = usePagination(25);

  const [profileName, setProfileName] = useState(user?.full_name || "");
  const [profileDept, setProfileDept] = useState(user?.department || "");
  const [savingProfile, setSavingProfile] = useState(false);

  const [currentPassword, setCurrentPassword] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [changingPwd, setChangingPwd] = useState(false);

  const reportsQuery = useApiQuery(() => governanceApi.listReports(token), [token]);
  const auditQuery = useApiQuery(
    () =>
      auditApi.list(token, {
        action: auditAction,
        resource_type: auditResource,
        actor_email: auditActor,
        page,
        page_size: pageSize,
      }),
    [token, auditAction, auditResource, auditActor, page, pageSize],
    { enabled: canAudit && activeTab === "audit" }
  );
  const auditSummaryQuery = useApiQuery(
    () => auditApi.summary(token),
    [token],
    { enabled: canAudit && activeTab === "audit" }
  );
  const usersQuery = useApiQuery(
    () => authApi.listUsers(token),
    [token],
    { enabled: hasRole("admin", "analyst") && activeTab === "users" }
  );
  const rolesQuery = useApiQuery(
    () => authApi.listRoles(token),
    [token],
    { enabled: activeTab === "users" }
  );

  async function handleExportSuspiciousCsv() {
    setExportingCsv(true);
    try {
      const { blob } = await governanceApi.downloadSuspiciousCsv(token);
      downloadBlob(`finsight-suspicious-${new Date().toISOString().slice(0, 10)}.csv`, blob);
      pushToast({
        title: "Compliance report generated",
        message: "Downloaded CSV and recorded report audit metadata.",
        tone: "green",
      });
      reportsQuery.refetch({ silent: true });
    } catch (err) {
      pushToast({ title: "Report export failed", message: err.message, tone: "red" });
    } finally {
      setExportingCsv(false);
    }
  }

  async function handleRoleChange(userId, roleName) {
    try {
      await authApi.updateUserRole(token, userId, { role_name: roleName });
      pushToast({ title: "Role updated", message: `User #${userId} assigned ${roleName}.`, tone: "green" });
      usersQuery.refetch({ silent: true });
    } catch (err) {
      pushToast({ title: "Role update failed", message: err.message, tone: "red" });
    }
  }

  async function handleToggleActive(targetUser) {
    try {
      await authApi.updateUserRole(token, targetUser.id, { is_active: !targetUser.is_active });
      pushToast({
        title: "Account updated",
        message: `${targetUser.email} ${!targetUser.is_active ? "activated" : "deactivated"}.`,
        tone: "green",
      });
      usersQuery.refetch({ silent: true });
    } catch (err) {
      pushToast({ title: "Update failed", message: err.message, tone: "red" });
    }
  }

  async function handleUpdateProfile(event) {
    event.preventDefault();
    setSavingProfile(true);
    try {
      await authApi.updateMe(token, {
        full_name: profileName.trim(),
        department: profileDept.trim(),
      });
      await refreshProfile();
      pushToast({ title: "Profile saved", message: "Your account details were updated.", tone: "green" });
    } catch (err) {
      pushToast({ title: "Profile update failed", message: err.message, tone: "red" });
    } finally {
      setSavingProfile(false);
    }
  }

  async function handlePasswordChange(event) {
    event.preventDefault();
    setChangingPwd(true);
    try {
      await authApi.changePassword(token, {
        current_password: currentPassword,
        new_password: newPassword,
      });
      setCurrentPassword("");
      setNewPassword("");
      pushToast({ title: "Password changed", message: "Your password was updated.", tone: "green" });
    } catch (err) {
      pushToast({ title: "Password change failed", message: err.message, tone: "red" });
    } finally {
      setChangingPwd(false);
    }
  }

  const tabs = [
    { id: "reports", label: "Regulatory Reports", badge: reportsQuery.data?.length ?? 0 },
    ...(canAudit ? [{ id: "audit", label: "Immutable Audit Trail" }] : []),
    ...(hasRole("admin", "analyst") ? [{ id: "users", label: "Users & RBAC" }] : []),
    { id: "account", label: "My Security" },
  ];

  return (
    <div className="fs-page">
      <header className="page-header">
        <div>
          <span className="eyebrow">Governance, audit &amp; RBAC</span>
          <h1>Reports &amp; Compliance</h1>
        </div>
        <div className="fs-header-actions">
          <button
            type="button"
            className="fs-btn fs-btn--primary"
            onClick={handleExportSuspiciousCsv}
            disabled={exportingCsv}
          >
            {exportingCsv ? "Generating..." : "Generate Suspicious CSV Report"}
          </button>
        </div>
      </header>

      <Tabs activeTab={activeTab} onChange={setActiveTab} tabs={tabs} />

      {activeTab === "reports" && (
        <section className="panel recent">
          <DataTable
            loading={reportsQuery.loading}
            rows={reportsQuery.data || []}
            exportFilename="finsight-report-catalog.csv"
            columns={[
              { key: "report_code", label: "Code" },
              { key: "title", label: "Report Title" },
              { key: "report_type", label: "Type", render: (r) => titleCase(r.report_type) },
              { key: "export_format", label: "Format", render: (r) => r.export_format.toUpperCase() },
              {
                key: "summary_json",
                label: "Records",
                align: "right",
                render: (r) => r.summary_json?.record_count ?? "-",
              },
              { key: "created_at", label: "Generated At", render: (r) => formatDateTime(r.created_at) },
            ]}
          />
        </section>
      )}

      {activeTab === "audit" && canAudit && (
        <div className="fs-stack">
          <section className="metrics-grid">
            <MetricCard
              label="Total Audit Events"
              value={auditSummaryQuery.data?.total_events ?? 0}
              tone="blue"
              icon="audit"
            />
            <MetricCard
              label="Unique Actors"
              value={auditSummaryQuery.data?.unique_actors ?? 0}
              tone="green"
              icon="users"
            />
            <MetricCard
              label="Actions Tracked"
              value={Object.keys(auditSummaryQuery.data?.by_action || {}).length}
              tone="yellow"
              icon="reports"
            />
            <MetricCard
              label="Resources Audited"
              value={Object.keys(auditSummaryQuery.data?.by_resource_type || {}).length}
              tone="blue"
              icon="audit"
            />
          </section>

          <section className="panel recent">
            <FilterBar
              searchValue={auditActor}
              onSearchChange={(val) => {
                setAuditActor(val);
                resetPage();
              }}
              searchPlaceholder="Filter by actor email..."
              onReset={() => {
                setAuditAction("");
                setAuditResource("");
                setAuditActor("");
                resetPage();
              }}
              filters={[
                {
                  key: "action",
                  label: "Action",
                  value: auditAction,
                  options: Object.keys(auditSummaryQuery.data?.by_action || {}),
                  onChange: (val) => {
                    setAuditAction(val);
                    resetPage();
                  },
                },
                {
                  key: "resource_type",
                  label: "Resource",
                  value: auditResource,
                  options: Object.keys(auditSummaryQuery.data?.by_resource_type || {}),
                  onChange: (val) => {
                    setAuditResource(val);
                    resetPage();
                  },
                },
              ]}
            />

            <DataTable
              loading={auditQuery.loading}
              rows={auditQuery.data?.items || []}
              exportFilename="finsight-audit-trail.csv"
              columns={[
                { key: "id", label: "Event #" },
                { key: "action", label: "Action", render: (r) => <StatusBadge value="info" label={r.action} /> },
                { key: "resource_type", label: "Resource" },
                { key: "resource_id", label: "Resource ID" },
                { key: "actor_email", label: "Actor" },
                { key: "ip_address", label: "IP Address" },
                { key: "created_at", label: "Timestamp", render: (r) => formatDateTime(r.created_at) },
              ]}
            />

            <PaginationBar
              meta={auditQuery.data?.meta}
              page={page}
              pageSize={pageSize}
              onPageChange={setPage}
              onPageSizeChange={setPageSize}
            />
          </section>
        </div>
      )}

      {activeTab === "users" && hasRole("admin", "analyst") && (
        <div className="fs-stack">
          <section className="panel recent">
            <DataTable
              loading={usersQuery.loading}
              rows={usersQuery.data || []}
              columns={[
                { key: "id", label: "ID" },
                { key: "full_name", label: "Name" },
                { key: "email", label: "Email" },
                { key: "department", label: "Department" },
                {
                  key: "role_name",
                  label: "Role",
                  render: (r) =>
                    isAdmin ? (
                      <select
                        value={r.role_name}
                        onChange={(e) => handleRoleChange(r.id, e.target.value)}
                      >
                        {(rolesQuery.data || []).map((role) => (
                          <option key={role.id} value={role.name}>
                            {role.name}
                          </option>
                        ))}
                      </select>
                    ) : (
                      <StatusBadge value="info" label={r.role_name} />
                    ),
                },
                {
                  key: "is_active",
                  label: "Status",
                  render: (r) => (
                    <StatusBadge
                      value={r.is_active ? "active" : "flagged"}
                      label={r.is_active ? "Active" : "Disabled"}
                    />
                  ),
                },
                ...(isAdmin
                  ? [
                      {
                        key: "toggle",
                        label: "Control",
                        sortable: false,
                        render: (r) => (
                          <button
                            type="button"
                            className="fs-btn fs-btn--ghost fs-btn--sm"
                            onClick={() => handleToggleActive(r)}
                          >
                            {r.is_active ? "Deactivate" : "Activate"}
                          </button>
                        ),
                      },
                    ]
                  : []),
              ]}
            />
          </section>
          <JsonViewer title="RBAC Permission Matrix" data={rolesQuery.data || []} />
        </div>
      )}

      {activeTab === "account" && (
        <section className="fs-two-col-grid">
          <article className="panel recent">
            <div className="panel-header" style={{ marginBottom: 14 }}>
              <div>
                <span>Account profile</span>
                <h3>Personal Details</h3>
              </div>
            </div>
            <form className="fs-stack" onSubmit={handleUpdateProfile}>
              <label className="fs-form-field">
                Full Name
                <input value={profileName} onChange={(e) => setProfileName(e.target.value)} />
              </label>
              <label className="fs-form-field">
                Department
                <input value={profileDept} onChange={(e) => setProfileDept(e.target.value)} />
              </label>
              <button type="submit" className="fs-btn fs-btn--primary" disabled={savingProfile}>
                {savingProfile ? "Saving..." : "Save Profile"}
              </button>
            </form>
          </article>

          <article className="panel recent">
            <div className="panel-header" style={{ marginBottom: 14 }}>
              <div>
                <span>Credentials</span>
                <h3>Rotate Password</h3>
              </div>
            </div>
            <form className="fs-stack" onSubmit={handlePasswordChange}>
              <label className="fs-form-field">
                Current Password
                <input
                  type="password"
                  value={currentPassword}
                  onChange={(e) => setCurrentPassword(e.target.value)}
                />
              </label>
              <label className="fs-form-field">
                New Password
                <input
                  type="password"
                  value={newPassword}
                  onChange={(e) => setNewPassword(e.target.value)}
                />
              </label>
              <button type="submit" className="fs-btn fs-btn--navy" disabled={changingPwd}>
                {changingPwd ? "Updating..." : "Update Password"}
              </button>
            </form>
          </article>
        </section>
      )}
    </div>
  );
}
