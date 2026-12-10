import { Icon } from "./Icons";

/**
 * Server-driven pagination bar with page size selector and range summary.
 */
export function PaginationBar({ meta, page, pageSize, onPageChange, onPageSizeChange }) {
  const total = meta?.total ?? 0;
  const totalPages = Math.max(1, meta?.total_pages ?? 1);
  const start = total === 0 ? 0 : (page - 1) * pageSize + 1;
  const end = Math.min(total, page * pageSize);

  return (
    <div className="fs-pagination">
      <div className="fs-pagination__summary">
        Showing <strong>{start}</strong>–<strong>{end}</strong> of <strong>{total}</strong> records
      </div>
      <div className="fs-pagination__controls">
        {onPageSizeChange && (
          <label className="fs-pagination__size">
            <span>Rows</span>
            <select value={pageSize} onChange={(e) => onPageSizeChange(Number(e.target.value))}>
              {[10, 20, 50, 100].map((size) => (
                <option key={size} value={size}>
                  {size}
                </option>
              ))}
            </select>
          </label>
        )}
        <button
          type="button"
          className="fs-btn fs-btn--ghost fs-btn--sm"
          disabled={page <= 1}
          onClick={() => onPageChange(page - 1)}
          aria-label="Previous page"
        >
          <Icon name="chevronLeft" size={14} />
          <span>Prev</span>
        </button>
        <span className="fs-pagination__page">
          Page {page} / {totalPages}
        </span>
        <button
          type="button"
          className="fs-btn fs-btn--ghost fs-btn--sm"
          disabled={page >= totalPages}
          onClick={() => onPageChange(page + 1)}
          aria-label="Next page"
        >
          <span>Next</span>
          <Icon name="chevronRight" size={14} />
        </button>
      </div>
    </div>
  );
}
