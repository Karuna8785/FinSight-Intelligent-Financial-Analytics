/**
 * Low-level HTTP & WebSocket transport client for the FinSight FastAPI backend.
 */

const DEFAULT_API_BASE = "http://127.0.0.1:8000/api/v1";

export function getApiBaseUrl() {
  if (typeof import.meta !== "undefined" && import.meta.env && import.meta.env.VITE_API_BASE_URL) {
    return String(import.meta.env.VITE_API_BASE_URL).replace(/\/+$/, "");
  }
  return DEFAULT_API_BASE;
}

export function getAlertsWebSocketUrl() {
  const apiBase = getApiBaseUrl();
  const wsBase = apiBase.replace(/^http:\/\//i, "ws://").replace(/^https:\/\//i, "wss://");
  return `${wsBase}/ws/alerts`;
}

export class ApiError extends Error {
  constructor(message, status = 500, detail = null) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.detail = detail;
  }
}

export function buildQueryString(params = {}) {
  const searchParams = new URLSearchParams();
  Object.entries(params).forEach(([key, value]) => {
    if (value === undefined || value === null || value === "") {
      return;
    }
    searchParams.append(key, String(value));
  });
  const encoded = searchParams.toString();
  return encoded ? `?${encoded}` : "";
}

async function parseErrorResponse(response) {
  const raw = await response.text();
  if (!raw) {
    return { message: `Request failed with status ${response.status}`, detail: null };
  }
  try {
    const parsed = JSON.parse(raw);
    if (typeof parsed.detail === "string") {
      return { message: parsed.detail, detail: parsed.detail };
    }
    if (Array.isArray(parsed.detail)) {
      const first = parsed.detail[0];
      const msg = first?.msg ? `${(first.loc || []).join(".")}: ${first.msg}` : raw;
      return { message: msg, detail: parsed.detail };
    }
    return { message: parsed.message || raw, detail: parsed };
  } catch {
    return { message: raw, detail: raw };
  }
}

let unauthorizedHandler = null;

export function registerUnauthorizedHandler(handler) {
  unauthorizedHandler = handler;
}

export async function apiRequest(path, { token = null, method = "GET", body = null, headers = {}, responseType = "json" } = {}) {
  const baseUrl = getApiBaseUrl();
  const url = `${baseUrl}${path}`;
  const isFormData = typeof FormData !== "undefined" && body instanceof FormData;

  const requestHeaders = {
    ...(isFormData ? {} : { "Content-Type": "application/json" }),
    ...(token ? { Authorization: `Bearer ${token}` } : {}),
    ...headers,
  };

  const response = await fetch(url, {
    method,
    headers: requestHeaders,
    body: body ? (isFormData ? body : JSON.stringify(body)) : undefined,
  });

  if (!response.ok) {
    const { message, detail } = await parseErrorResponse(response);
    if (response.status === 401 && typeof unauthorizedHandler === "function") {
      unauthorizedHandler();
    }
    throw new ApiError(message, response.status, detail);
  }

  if (responseType === "blob") {
    return {
      blob: await response.blob(),
      contentDisposition: response.headers.get("content-disposition") || "",
    };
  }
  if (responseType === "text") {
    return response.text();
  }
  if (response.status === 204) {
    return null;
  }
  return response.json();
}
