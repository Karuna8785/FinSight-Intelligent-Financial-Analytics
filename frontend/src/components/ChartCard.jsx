/**
 * Standard analytical chart panel wrapper with header metadata and actions.
 */
export function ChartCard({ eyebrow, title, subtitle = null, action = null, height = 280, children, className = "" }) {
  return (
    <article className={`panel fs-chart-card ${className}`}>
      <div className="panel-header">
        <div>
          {eyebrow && <span>{eyebrow}</span>}
          <h3>{title}</h3>
        </div>
        <div className="fs-chart-card__right">
          {subtitle && <small>{subtitle}</small>}
          {action}
        </div>
      </div>
      <div className="fs-chart-card__body" style={{ height }}>
        {children}
      </div>
    </article>
  );
}
