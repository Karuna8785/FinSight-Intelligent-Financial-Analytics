import test from "node:test";
import assert from "node:assert/strict";

import {
  apiKeysApi,
  fraudApi,
  platformOpsApi,
  rulesApi,
  webhooksApi,
} from "../../src/api/endpoints.js";

test("new domain endpoint wrappers hit expected FinSight REST paths", async () => {
  const calls = [];
  const originalFetch = globalThis.fetch;
  globalThis.fetch = async (url, init) => {
    calls.push({ url, method: init.method });
    return {
      ok: true,
      status: 200,
      json: async () => ({ ok: true }),
    };
  };

  try {
    await fraudApi.driftMonitor("tok");
    await fraudApi.customerSegments("tok", 3);
    await rulesApi.simulate("tok", { amount_usd: 5000 });
    await webhooksApi.list("tok");
    await apiKeysApi.catalog("tok");
    await platformOpsApi.verifyAuditChain("tok");
    await platformOpsApi.chargebackAnalytics("tok");

    assert.deepEqual(
      calls.map((c) => `${c.method} ${c.url.replace("http://127.0.0.1:8000/api/v1", "")}`),
      [
        "GET /fraud/drift-monitor",
        "GET /fraud/customer-segments?n_clusters=3",
        "POST /rules/simulate",
        "GET /webhooks",
        "GET /api-keys/permissions/catalog",
        "GET /compliance/audit-chain/verify",
        "GET /compliance/chargebacks/analytics",
      ]
    );
  } finally {
    globalThis.fetch = originalFetch;
  }
});
