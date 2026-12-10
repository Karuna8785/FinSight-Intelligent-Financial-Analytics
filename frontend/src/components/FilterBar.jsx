import { Icon } from "./Icons";

/**
 * Search and multi-select filter toolbar for FinSight list workspaces.
 */
export function FilterBar({
  searchValue = "",
  onSearchChange = null,
  searchPlaceholder = "Search...",
  filters = [],
  onReset = null,
  extra = null,
}) {
  return (
    <div className="fs-filterbar">
      {onSearchChange && (
        <label className="fs-search-input">
          <Icon name="search" size={15} />
          <input
            type="search"
            value={searchValue}
            onChange={(e) => onSearchChange(e.target.value)}
            placeholder={searchPlaceholder}
          />
        </label>
      )}
      <div className="fs-filterbar__selects">
        {filters.map((filter) => (
          <label key={filter.key} className="fs-filter-select">
            <span>{filter.label}</span>
            <select
              value={filter.value ?? ""}
              onChange={(e) => filter.onChange(e.target.value)}
            >
              <option value="">All</option>
              {filter.options.map((opt) => {
                const value = typeof opt === "string" ? opt : opt.value;
                const label = typeof opt === "string" ? opt : opt.label;
                return (
                  <option key={value} value={value}>
                    {label}
                  </option>
                );
              })}
            </select>
          </label>
        ))}
        {onReset && (
          <button type="button" className="fs-btn fs-btn--ghost fs-btn--sm" onClick={onReset}>
            Reset
          </button>
        )}
      </div>
      {extra && <div className="fs-filterbar__extra">{extra}</div>}
    </div>
  );
}
