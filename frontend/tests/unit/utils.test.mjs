import test from "node:test";
import assert from "node:assert/strict";

import {
  buildCsvString,
  escapeCsvCell,
  formatCompactCurrency,
  formatCurrency,
  formatPercent,
  getToneForStatus,
  titleCase,
} from "../../src/utils/formatters.js";
import {
  hasValidationErrors,
  isValidEmail,
  validateAdhocFraudInput,
  validateCustomerCreate,
  validateInvestigationCreate,
  validateLoginForm,
  validateTransactionCreate,
} from "../../src/utils/validators.js";

test("formatCurrency handles USD, EUR, JPY and invalid inputs", () => {
  assert.equal(formatCurrency(12500, "USD"), "$12,500");
  assert.equal(formatCurrency(null, "USD"), "$0");
  assert.match(formatCurrency(5000, "JPY"), /5,000/);
  assert.match(formatCompactCurrency(1500000, "USD"), /1\.5M/);
});

test("formatPercent and titleCase format domain values accurately", () => {
  assert.equal(formatPercent(0.842, 1), "84.2%");
  assert.equal(formatPercent(72.4, 1, true), "72.4%");
  assert.equal(titleCase("resolved_false_positive"), "Resolved False Positive");
});

test("getToneForStatus maps statuses to expected UI tones", () => {
  assert.equal(getToneForStatus("completed"), "green");
  assert.equal(getToneForStatus("under_review"), "yellow");
  assert.equal(getToneForStatus("critical"), "red");
  assert.equal(getToneForStatus("closed"), "blue");
  assert.equal(getToneForStatus("unknown_state"), "neutral");
});

test("escapeCsvCell and buildCsvString properly quote commas and quotes", () => {
  assert.equal(escapeCsvCell('Acme, "Inc"'), '"Acme, ""Inc"""');
  const csv = buildCsvString(
    [
      { key: "ref", label: "Reference" },
      { key: "amount", label: "Amount" },
    ],
    [{ ref: "TX-100", amount: 420.5 }]
  );
  assert.equal(csv, "Reference,Amount\r\nTX-100,420.5");
});

test("validators catch invalid payloads and accept valid payloads", () => {
  assert.equal(isValidEmail("analyst@finsight.local"), true);
  assert.equal(isValidEmail("bad-email"), false);

  assert.equal(hasValidationErrors(validateLoginForm({ identifier: "", password: "" })), true);
  assert.equal(
    hasValidationErrors(validateLoginForm({ identifier: "analyst", password: "secret" })),
    false
  );

  const txErrs = validateTransactionCreate({
    customer_id: 0,
    original_amount: -10,
    merchant_name: "",
    merchant_category: "",
    original_currency: "US",
    country: "U",
  });
  assert.equal(Object.keys(txErrs).length, 6);

  const validTx = validateTransactionCreate({
    customer_id: 1,
    original_amount: 250,
    merchant_name: "CloudOps",
    merchant_category: "saas",
    original_currency: "USD",
    country: "US",
  });
  assert.equal(hasValidationErrors(validTx), false);

  assert.equal(
    hasValidationErrors(
      validateCustomerCreate({
        customer_code: "CUST-1",
        full_name: "Ada",
        email: "ada@acme.io",
        account_balance_usd: 100,
      })
    ),
    false
  );
  assert.equal(
    hasValidationErrors(validateInvestigationCreate({ title: "A", description: "Short" })),
    true
  );
  assert.equal(
    hasValidationErrors(
      validateAdhocFraudInput({ amount_usd: 500, hour_of_day: 25, tx_count_24h: -1 })
    ),
    true
  );
});
