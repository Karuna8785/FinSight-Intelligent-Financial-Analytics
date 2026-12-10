/**
 * Formatting, CSV export, and domain display helpers for FinSight.
 */

const CURRENCY_LOCALES = {
  USD: "en-US",
  EUR: "de-DE",
  GBP: "en-GB",
  CAD: "en-CA",
  INR: "en-IN",
  JPY: "ja-JP",
};

export const SUPPORTED_CURRENCIES = ["USD", "EUR", "GBP", "CAD", "INR", "JPY"];

export const TRANSACTION_CHANNELS = ["card", "wire", "ach", "wallet", "crypto_ramp"];

export const TRANSACTION_STATUSES = [
  "completed",
  "pending",
  "flagged",
  "under_review",
  "blocked",
  "reversed",
];

export const RISK_LEVELS = ["low", "medium", "high", "critical"];

export const INVESTIGATION_STATUSES = [
  "open",
  "in_progress",
  "escalated",
  "resolved_fraud",
  "resolved_false_positive",
  "closed",
];

export const INVESTIGATION_PRIORITIES = ["low", "medium", "high", "critical"];

export const ALERT_SEVERITIES = ["info", "warning", "high", "critical"];

export function formatCurrency(value, currency = "USD", fractionDigits = 0) {
  const numeric = Number(value ?? 0);
  if (!Number.isFinite(numeric)) {
    return "$0";
  }
  const code = String(currency || "USD").toUpperCase();
  const locale = CURRENCY_LOCALES[code] || "en-US";
  const maxDigits = code === "JPY" ? 0 : fractionDigits;
  try {
    return new Intl.NumberFormat(locale, {
      style: "currency",
      currency: code,
      minimumFractionDigits: maxDigits,
      maximumFractionDigits: maxDigits,
    }).format(numeric);
  } catch {
    return `${code} ${numeric.toFixed(maxDigits)}`;
  }
}

export function formatCompactCurrency(value, currency = "USD") {
  const numeric = Number(value ?? 0);
  if (!Number.isFinite(numeric)) {
    return "$0";
  }
  const code = String(currency || "USD").toUpperCase();
  try {
    return new Intl.NumberFormat("en-US", {
      style: "currency",
      currency: code,
      notation: "compact",
      maximumFractionDigits: 1,
    }).format(numeric);
  } catch {
    return formatCurrency(numeric, code, 0);
  }
}

export function formatNumber(value, maximumFractionDigits = 0) {
  const numeric = Number(value ?? 0);
  if (!Number.isFinite(numeric)) {
    return "0";
  }
  return new Intl.NumberFormat("en-US", { maximumFractionDigits }).format(numeric);
}

export function formatPercent(value, decimals = 1, alreadyScaled = false) {
  const numeric = Number(value ?? 0);
  if (!Number.isFinite(numeric)) {
    return "0%";
  }
  const pct = alreadyScaled ? numeric : numeric * 100;
  return `${pct.toFixed(decimals)}%`;
}

export function formatDateTime(isoString) {
  if (!isoString) {
    return "-";
  }
  const parsed = new Date(isoString);
  if (Number.isNaN(parsed.getTime())) {
    return String(isoString);
  }
  return new Intl.DateTimeFormat("en-US", {
    year: "numeric",
    month: "short",
    day: "2-digit",
    hour: "2-digit",
    minute: "2-digit",
  }).format(parsed);
}

export function formatDateShort(isoString) {
  if (!isoString) {
    return "-";
  }
  const parsed = new Date(isoString);
  if (Number.isNaN(parsed.getTime())) {
    return String(isoString);
  }
  return new Intl.DateTimeFormat("en-US", {
    year: "numeric",
    month: "short",
    day: "2-digit",
  }).format(parsed);
}

export function formatRelativeTime(isoString, nowMs = Date.now()) {
  if (!isoString) {
    return "-";
  }
  const parsed = new Date(isoString);
  if (Number.isNaN(parsed.getTime())) {
    return String(isoString);
  }
  const diffSec = Math.round((nowMs - parsed.getTime()) / 1000);
  if (diffSec < 60) {
    return diffSec <= 5 ? "just now" : `${diffSec}s ago`;
  }
  const diffMin = Math.round(diffSec / 60);
  if (diffMin < 60) {
    return `${diffMin}m ago`;
  }
  const diffHr = Math.round(diffMin / 60);
  if (diffHr < 24) {
    return `${diffHr}h ago`;
  }
  const diffDays = Math.round(diffHr / 24);
  return `${diffDays}d ago`;
}

export function escapeCsvCell(value) {
  if (value === null || value === undefined) {
    return "";
  }
  const text = typeof value === "object" ? JSON.stringify(value) : String(value);
  if (/[",\r\n]/.test(text)) {
    return `"${text.replace(/"/g, '""')}"`;
  }
  return text;
}

export function buildCsvString(columns, rows) {
  const header = columns.map((col) => escapeCsvCell(col.label || col.key || col)).join(",");
  const lines = rows.map((row) =>
    columns
      .map((col) => {
        const key = col.key || col;
        const val = typeof col.rawValue === "function" ? col.rawValue(row) : row[key];
        return escapeCsvCell(val);
      })
      .join(",")
  );
  return [header, ...lines].join("\r\n");
}

export function downloadTextFile(filename, content, mimeType = "text/csv;charset=utf-8;") {
  const blob = new Blob([content], { type: mimeType });
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = filename;
  document.body.appendChild(link);
  link.click();
  document.body.removeChild(link);
  URL.revokeObjectURL(url);
}

export function downloadBlob(filename, blob) {
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = filename;
  document.body.appendChild(link);
  link.click();
  document.body.removeChild(link);
  URL.revokeObjectURL(url);
}

export function getToneForStatus(statusValue) {
  const key = String(statusValue || "").toLowerCase();
  if (["completed", "matched", "resolved_false_positive", "low", "active", "acknowledged", "resolved"].includes(key)) {
    return "green";
  }
  if (["pending", "in_progress", "medium", "warning", "under_review", "open", "unmatched_external"].includes(key)) {
    return "yellow";
  }
  if (["high", "critical", "flagged", "blocked", "escalated", "resolved_fraud", "amount_mismatch", "unmatched_internal"].includes(key)) {
    return "red";
  }
  if (["info", "closed", "reversed"].includes(key)) {
    return "blue";
  }
  return "neutral";
}

export function titleCase(value) {
  return String(value || "")
    .replace(/_/g, " ")
    .replace(/\b\w/g, (ch) => ch.toUpperCase());
}
