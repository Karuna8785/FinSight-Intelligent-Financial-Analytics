/**
 * Domain-grouped API service functions wrapping every FinSight v1 endpoint.
 */

import { apiRequest, buildQueryString } from "./client.js";

export const authApi = {
  login: (payload) => apiRequest("/auth/login", { method: "POST", body: payload }),
  register: (payload) => apiRequest("/auth/register", { method: "POST", body: payload }),
  me: (token) => apiRequest("/auth/me", { token }),
  updateMe: (token, payload) => apiRequest("/auth/me", { token, method: "PATCH", body: payload }),
  changePassword: (token, payload) =>
    apiRequest("/auth/change-password", { token, method: "POST", body: payload }),
  listRoles: (token) => apiRequest("/auth/roles", { token }),
  listUsers: (token) => apiRequest("/auth/users", { token }),
  updateUserRole: (token, userId, payload) =>
    apiRequest(`/auth/users/${userId}/role`, { token, method: "PATCH", body: payload }),
};

export const analyticsApi = {
  dashboard: (token, params = {}) =>
    apiRequest(`/analytics/dashboard${buildQueryString(params)}`, { token }),
  expenses: (token) => apiRequest("/analytics/expenses", { token }),
  forecast: (token, horizonMonths = 6) =>
    apiRequest(`/analytics/forecast${buildQueryString({ horizon_months: horizonMonths })}`, {
      token,
    }),
};

export const transactionsApi = {
  list: (token, params = {}) =>
    apiRequest(`/transactions${buildQueryString(params)}`, { token }),
  get: (token, transactionId) => apiRequest(`/transactions/${transactionId}`, { token }),
  create: (token, payload) =>
    apiRequest("/transactions", { token, method: "POST", body: payload }),
  updateStatus: (token, transactionId, payload) =>
    apiRequest(`/transactions/${transactionId}/status`, {
      token,
      method: "PATCH",
      body: payload,
    }),
  importCsv: (token, file) => {
    const formData = new FormData();
    formData.append("file", file);
    return apiRequest("/transactions/import-csv", {
      token,
      method: "POST",
      body: formData,
    });
  },
  currencies: (token) => apiRequest("/transactions/currencies", { token }),
  multiCurrencyAnalytics: (token) =>
    apiRequest("/transactions/multi-currency-analytics", { token }),
};

export const customersApi = {
  list: (token, params = {}) =>
    apiRequest(`/customers${buildQueryString(params)}`, { token }),
  get: (token, customerId) => apiRequest(`/customers/${customerId}`, { token }),
  create: (token, payload) =>
    apiRequest("/customers", { token, method: "POST", body: payload }),
  update: (token, customerId, payload) =>
    apiRequest(`/customers/${customerId}`, { token, method: "PATCH", body: payload }),
};

export const riskApi = {
  distribution: (token) => apiRequest("/risk/distribution", { token }),
  suspicious: (token, params = {}) =>
    apiRequest(`/risk/suspicious${buildQueryString(params)}`, { token }),
};

export const fraudApi = {
  modelMetrics: (token) => apiRequest("/fraud/model-metrics", { token }),
  train: (token, payload) =>
    apiRequest("/fraud/train", { token, method: "POST", body: payload }),
  predictAdhoc: (token, payload) =>
    apiRequest("/fraud/predict-adhoc", { token, method: "POST", body: payload }),
  predictTransaction: (token, transactionId, threshold = 0.5) =>
    apiRequest(`/fraud/predict/${transactionId}${buildQueryString({ threshold })}`, {
      token,
      method: "POST",
    }),
  predictions: (token, limit = 50) =>
    apiRequest(`/fraud/predictions${buildQueryString({ limit })}`, { token }),
  driftMonitor: (token) => apiRequest("/fraud/drift-monitor", { token }),
  anomalies: (token, contamination = 0.12) =>
    apiRequest(`/fraud/anomalies${buildQueryString({ contamination })}`, { token }),
  customerSegments: (token, nClusters = 4) =>
    apiRequest(`/fraud/customer-segments${buildQueryString({ n_clusters: nClusters })}`, {
      token,
    }),
  thresholdOptimizer: (token, fpCost = 15, fnCost = 450) =>
    apiRequest(
      `/fraud/threshold-optimizer${buildQueryString({
        false_positive_cost: fpCost,
        false_negative_cost: fnCost,
      })}`,
      { token, method: "POST" }
    ),
};

export const reconciliationApi = {
  run: (token) => apiRequest("/reconciliation/run", { token, method: "POST" }),
  latest: (token) => apiRequest("/reconciliation/latest", { token }),
  payments: (token) => apiRequest("/reconciliation/payments", { token }),
  addPayment: (token, payload) =>
    apiRequest("/reconciliation/payments", { token, method: "POST", body: payload }),
};

export const governanceApi = {
  listInvestigations: (token, params = {}) =>
    apiRequest(`/investigations${buildQueryString(params)}`, { token }),
  getInvestigation: (token, investigationId) =>
    apiRequest(`/investigations/${investigationId}`, { token }),
  createInvestigation: (token, payload) =>
    apiRequest("/investigations", { token, method: "POST", body: payload }),
  updateInvestigation: (token, investigationId, payload) =>
    apiRequest(`/investigations/${investigationId}`, {
      token,
      method: "PATCH",
      body: payload,
    }),
  addInvestigationNote: (token, investigationId, payload) =>
    apiRequest(`/investigations/${investigationId}/notes`, {
      token,
      method: "POST",
      body: payload,
    }),
  listAlerts: (token, params = {}) =>
    apiRequest(`/alerts${buildQueryString(params)}`, { token }),
  createAlert: (token, payload) =>
    apiRequest("/alerts", { token, method: "POST", body: payload }),
  acknowledgeAlert: (token, alertId, statusValue = "acknowledged") =>
    apiRequest(`/alerts/${alertId}`, {
      token,
      method: "PATCH",
      body: { status: statusValue },
    }),
  listReports: (token) => apiRequest("/reports", { token }),
  downloadSuspiciousCsv: (token) =>
    apiRequest("/reports/suspicious-transactions/csv", {
      token,
      method: "POST",
      responseType: "blob",
    }),
};

export const auditApi = {
  list: (token, params = {}) =>
    apiRequest(`/audit-logs${buildQueryString(params)}`, { token }),
  summary: (token) => apiRequest("/audit-logs/summary", { token }),
};

export const rulesApi = {
  list: (token, activeOnly = false) =>
    apiRequest(`/rules${buildQueryString({ active_only: activeOnly || undefined })}`, { token }),
  create: (token, payload) => apiRequest("/rules", { token, method: "POST", body: payload }),
  update: (token, ruleId, payload) =>
    apiRequest(`/rules/${ruleId}`, { token, method: "PATCH", body: payload }),
  versions: (token, ruleId) => apiRequest(`/rules/${ruleId}/versions`, { token }),
  simulate: (token, payload) =>
    apiRequest("/rules/simulate", { token, method: "POST", body: payload }),
};

export const webhooksApi = {
  list: (token) => apiRequest("/webhooks", { token }),
  create: (token, payload) => apiRequest("/webhooks", { token, method: "POST", body: payload }),
  dispatch: (token, subscriptionId, payload) =>
    apiRequest(`/webhooks/${subscriptionId}/dispatch`, { token, method: "POST", body: payload }),
  deliveries: (token, subscriptionId) =>
    apiRequest(`/webhooks/${subscriptionId}/deliveries`, { token }),
};

export const apiKeysApi = {
  list: (token) => apiRequest("/api-keys", { token }),
  create: (token, payload) => apiRequest("/api-keys", { token, method: "POST", body: payload }),
  revoke: (token, keyId) => apiRequest(`/api-keys/${keyId}`, { token, method: "DELETE" }),
  catalog: (token) => apiRequest("/api-keys/permissions/catalog", { token }),
};

export const platformOpsApi = {
  dataQualityReport: (token) => apiRequest("/data-quality/report", { token }),
  ledgerInvariants: (token) => apiRequest("/data-quality/ledger-invariants", { token }),
  verifyAuditChain: (token) => apiRequest("/compliance/audit-chain/verify", { token }),
  sarDossier: (token, investigationId, maskPii = true) =>
    apiRequest(`/compliance/sar/${investigationId}${buildQueryString({ mask_pii: maskPii })}`, {
      token,
    }),
  listChargebacks: (token) => apiRequest("/compliance/chargebacks", { token }),
  createChargeback: (token, payload) =>
    apiRequest("/compliance/chargebacks", { token, method: "POST", body: payload }),
  chargebackAnalytics: (token) => apiRequest("/compliance/chargebacks/analytics", { token }),
};
