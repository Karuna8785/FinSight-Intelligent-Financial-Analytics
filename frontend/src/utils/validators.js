/**
 * Client-side validation helpers aligned with FinSight backend Pydantic constraints.
 */

const EMAIL_PATTERN = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;

export function isValidEmail(email) {
  return EMAIL_PATTERN.test(String(email || "").trim());
}

export function validateLoginForm(values) {
  const errors = {};
  if (!String(values.identifier || "").trim()) {
    errors.identifier = "Email or username is required.";
  }
  if (!String(values.password || "")) {
    errors.password = "Password is required.";
  }
  return errors;
}

export function validateRegisterForm(values) {
  const errors = {};
  if (!isValidEmail(values.email)) {
    errors.email = "Enter a valid work email address.";
  }
  if (String(values.username || "").trim().length < 3) {
    errors.username = "Username must be at least 3 characters.";
  }
  if (String(values.full_name || "").trim().length < 2) {
    errors.full_name = "Full name is required.";
  }
  if (String(values.password || "").length < 8) {
    errors.password = "Password must be at least 8 characters.";
  }
  return errors;
}

export function validateTransactionCreate(values) {
  const errors = {};
  const customerId = Number(values.customer_id);
  if (!Number.isInteger(customerId) || customerId <= 0) {
    errors.customer_id = "Select a valid customer.";
  }
  const amount = Number(values.original_amount);
  if (!Number.isFinite(amount) || amount <= 0) {
    errors.original_amount = "Amount must be greater than zero.";
  }
  if (!String(values.merchant_name || "").trim() || String(values.merchant_name).trim().length < 2) {
    errors.merchant_name = "Merchant name must be at least 2 characters.";
  }
  if (!String(values.merchant_category || "").trim() || String(values.merchant_category).trim().length < 2) {
    errors.merchant_category = "Merchant category is required.";
  }
  if (!String(values.original_currency || "").trim() || String(values.original_currency).trim().length < 3) {
    errors.original_currency = "Use a 3-letter ISO currency code.";
  }
  const country = String(values.country || "").trim();
  if (country.length < 2 || country.length > 8) {
    errors.country = "Use a valid country code (2-8 chars).";
  }
  return errors;
}

export function validateCustomerCreate(values) {
  const errors = {};
  if (!String(values.customer_code || "").trim()) {
    errors.customer_code = "Customer code is required (e.g. CUST-1050).";
  }
  if (String(values.full_name || "").trim().length < 2) {
    errors.full_name = "Customer name is required.";
  }
  if (!isValidEmail(values.email)) {
    errors.email = "Enter a valid email address.";
  }
  if (Number(values.account_balance_usd) < 0) {
    errors.account_balance_usd = "Account balance cannot be negative.";
  }
  return errors;
}

export function validateInvestigationCreate(values) {
  const errors = {};
  if (String(values.title || "").trim().length < 4) {
    errors.title = "Case title must be at least 4 characters.";
  }
  if (String(values.description || "").trim().length < 6) {
    errors.description = "Provide a brief summary of the suspected activity.";
  }
  return errors;
}

export function validateAlertCreate(values) {
  const errors = {};
  if (String(values.title || "").trim().length < 3) {
    errors.title = "Alert title is required.";
  }
  if (String(values.message || "").trim().length < 5) {
    errors.message = "Alert message is required.";
  }
  return errors;
}

export function validatePaymentRecordCreate(values) {
  const errors = {};
  if (!String(values.external_payment_id || "").trim()) {
    errors.external_payment_id = "External payment ID is required.";
  }
  if (!String(values.transaction_ref || "").trim()) {
    errors.transaction_ref = "Transaction reference is required.";
  }
  if (Number(values.amount_usd) <= 0 || !Number.isFinite(Number(values.amount_usd))) {
    errors.amount_usd = "Settlement amount must be positive.";
  }
  return errors;
}

export function validateAdhocFraudInput(values) {
  const errors = {};
  const amount = Number(values.amount_usd);
  if (!Number.isFinite(amount) || amount <= 0) {
    errors.amount_usd = "Amount USD must be greater than zero.";
  }
  const hour = Number(values.hour_of_day);
  if (!Number.isInteger(hour) || hour < 0 || hour > 23) {
    errors.hour_of_day = "Hour of day must be between 0 and 23.";
  }
  const tx24h = Number(values.tx_count_24h);
  if (!Number.isInteger(tx24h) || tx24h < 0) {
    errors.tx_count_24h = "24h transaction count cannot be negative.";
  }
  return errors;
}

export function hasValidationErrors(errors) {
  return Object.keys(errors || {}).length > 0;
}
