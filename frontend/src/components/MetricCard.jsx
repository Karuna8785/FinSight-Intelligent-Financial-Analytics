import { Icon } from "./Icons";

/**
 * KPI metric card displaying primary statistic, change badge, and semantic tone accent.
 */
export function MetricCard({ label, value, change, subtitle, tone = "blue", icon = "analytics", onClick }) {
  const Tag = onClick ? "button" : "article";
  return (
    <Tag
      type={onClick ? "button" : undefined}
      className={`fs-metric ${onClick ? "fs-metric--interactive" : ""}`}
      onClick={onClick}
    >
      <div className={`fs-metric__icon fs-metric__icon--${tone}`}>
        <Icon name={icon} size={18} />
      </div>
      <div className="fs-metric__body">
        <span className="fs-metric__label">{label}</span>
        <strong className="fs-metric__value">{value}</strong>
        {subtitle && <span className="fs-metric__sub">{subtitle}</span>}
      </div>
      {change && (
        <small className={`fs-metric__delta fs-metric__delta--${tone === "red" ? "negative" : tone === "yellow" ? "warn" : "positive"}`}>
          {change}
        </small>
      )}
    </Tag>
  );
}
