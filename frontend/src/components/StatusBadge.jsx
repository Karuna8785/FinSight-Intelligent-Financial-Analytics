import { getToneForStatus, titleCase } from "../utils/formatters";

/**
 * Semantic pill badge for transaction status, risk tier, alert severity, and workflow state.
 */
export function StatusBadge({ value, tone = null, label = null }) {
  const resolvedTone = tone || getToneForStatus(value);
  const text = label || titleCase(value || "unknown");
  return (
    <span className={`fs-badge fs-badge--${resolvedTone}`}>
      <span className="fs-badge__dot" aria-hidden="true" />
      <span>{text}</span>
    </span>
  );
}
