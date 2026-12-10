import test from "node:test";
import assert from "node:assert/strict";

import {
  ApiError,
  apiRequest,
  buildQueryString,
  getAlertsWebSocketUrl,
  getApiBaseUrl,
  registerUnauthorizedHandler,
} from "../../src/api/client.js";

test("buildQueryString skips empty values and encodes parameters", () => {
  const qs = buildQueryString({
    search: "acme corp",
    status: "",
    risk_level: null,
    page: 2,
    is_suspicious: true,
  });
  assert.equal(qs, "?search=acme+corp&page=2&is_suspicious=true");
  assert.equal(buildQueryString({}), "");
});

test("getAlertsWebSocketUrl converts HTTP base URL to WS URL", () => {
  assert.equal(getApiBaseUrl(), "http://127.0.0.1:8000/api/v1");
  assert.equal(getAlertsWebSocketUrl(), "ws://127.0.0.1:8000/api/v1/ws/alerts");
});

test("apiRequest parses JSON responses and triggers unauthorized handler on 401", async () => {
  const originalFetch = globalThis.fetch;
  let unauthorizedTriggered = false;
  registerUnauthorizedHandler(() => {
    unauthorizedTriggered = true;
  });

  try {
    globalThis.fetch = async (url, init) => {
      assert.equal(url, "http://127.0.0.1:8000/api/v1/analytics/dashboard");
      assert.equal(init.headers.Authorization, "Bearer token-123");
      return {
        ok: true,
        status: 200,
        json: async () => ({ total_transaction_volume_usd: 1000 }),
      };
    };

    const okResult = await apiRequest("/analytics/dashboard", { token: "token-123" });
    assert.equal(okResult.total_transaction_volume_usd, 1000);

    globalThis.fetch = async () => ({
      ok: false,
      status: 401,
      text: async () => JSON.stringify({ detail: "Token expired" }),
    });

    await assert.rejects(
      () => apiRequest("/auth/me", { token: "bad" }),
      (err) => err instanceof ApiError && err.status === 401 && err.message === "Token expired"
    );
    assert.equal(unauthorizedTriggered, true);
  } finally {
    globalThis.fetch = originalFetch;
    registerUnauthorizedHandler(null);
  }
});
