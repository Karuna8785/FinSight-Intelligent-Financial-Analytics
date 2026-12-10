import { Icon } from "./Icons";

/**
 * Informative empty state card with optional primary action.
 */
export function EmptyState({ title = "Nothing to display", description = "", icon = "search", action = null }) {
  return (
    <div className="fs-empty">
      <div className="fs-empty__icon">
        <Icon name={icon} size={22} />
      </div>
      <h4>{title}</h4>
      {description && <p>{description}</p>}
      {action}
    </div>
  );
}
