import { useMemo, useState } from "react";
import { buildCsvString, downloadTextFile } from "../utils/formatters";
import { EmptyState } from "./EmptyState";
import { Icon } from "./Icons";

/**
 * Reusable sortable, exportable financial data table with row inspection support.
 *
 * Column descriptor shape:
 * { key: string, label: string, sortable?: boolean, align?: "left"|"right",
 *   render?: (row) => ReactNode, rawValue?: (row) => any }
 */
export function DataTable({
  columns,
  rows = [],
  loading = false,
  emptyTitle = "No matching records",
  emptyDescription = "Adjust your active filters or create a new record.",
  onRowClick = null,
  exportFilename = null,
  sortBy: controlledSortBy = null,
  sortDir: controlledSortDir = null,
  onSortChange = null,
  toolbarExtra = null,
}) {
  const [localSortBy, setLocalSortBy] = useState(null);
  const [localSortDir, setLocalSortDir] = useState("asc");

  const activeSortBy = controlledSortBy !== null ? controlledSortBy : localSortBy;
  const activeSortDir = controlledSortDir !== null ? controlledSortDir : localSortDir;

  const normalizedColumns = useMemo(
    () =>
      columns.map((col) =>
        typeof col === "string" ? { key: col, label: col.replace(/_/g, " "), sortable: true } : col
      ),
    [columns]
  );

  const sortedRows = useMemo(() => {
    if (onSortChange || !activeSortBy) {
      return rows;
    }
    const targetCol = normalizedColumns.find((c) => c.key === activeSortBy);
    const getVal = (row) =>
      typeof targetCol?.rawValue === "function" ? targetCol.rawValue(row) : row[activeSortBy];

    return [...rows].sort((a, b) => {
      const va = getVal(a);
      const vb = getVal(b);
      if (va === vb) return 0;
      if (va === null || va === undefined) return 1;
      if (vb === null || vb === undefined) return -1;
      const cmp =
        typeof va === "number" && typeof vb === "number"
          ? va - vb
          : String(va).localeCompare(String(vb), undefined, { numeric: true });
      return activeSortDir === "asc" ? cmp : -cmp;
    });
  }, [rows, activeSortBy, activeSortDir, normalizedColumns, onSortChange]);

  function handleSort(colKey) {
    const nextDir = activeSortBy === colKey && activeSortDir === "asc" ? "desc" : "asc";
    if (onSortChange) {
      onSortChange(colKey, nextDir);
    } else {
      setLocalSortBy(colKey);
      setLocalSortDir(nextDir);
    }
  }

  function handleExportCsv() {
    const csv = buildCsvString(normalizedColumns, sortedRows);
    downloadTextFile(exportFilename || "finsight-export.csv", csv);
  }

  return (
    <div className="fs-table-container">
      {(exportFilename || toolbarExtra) && (
        <div className="fs-table-toolbar">
          <div className="fs-table-toolbar__left">{toolbarExtra}</div>
          {exportFilename && sortedRows.length > 0 && (
            <button type="button" className="fs-btn fs-btn--ghost fs-btn--sm" onClick={handleExportCsv}>
              <Icon name="download" size={14} />
              <span>Export CSV ({sortedRows.length})</span>
            </button>
          )}
        </div>
      )}

      {loading ? (
        <div className="fs-table-skeleton" aria-busy="true">
          {[0, 1, 2, 3, 4].map((idx) => (
            <div key={idx} className="fs-skeleton-row" />
          ))}
        </div>
      ) : sortedRows.length === 0 ? (
        <EmptyState title={emptyTitle} description={emptyDescription} />
      ) : (
        <div className="table-wrap">
          <table className="fs-table">
            <thead>
              <tr>
                {normalizedColumns.map((col) => {
                  const sortable = col.sortable !== false;
                  const isSorted = activeSortBy === col.key;
                  return (
                    <th
                      key={col.key}
                      className={col.align === "right" ? "fs-align-right" : ""}
                    >
                      {sortable ? (
                        <button
                          type="button"
                          className={`fs-th-sort ${isSorted ? "is-active" : ""}`}
                          onClick={() => handleSort(col.key)}
                        >
                          <span>{col.label}</span>
                          <span className="fs-sort-indicator">
                            {isSorted ? (activeSortDir === "asc" ? "↑" : "↓") : "↕"}
                          </span>
                        </button>
                      ) : (
                        col.label
                      )}
                    </th>
                  );
                })}
              </tr>
            </thead>
            <tbody>
              {sortedRows.map((row, idx) => (
                <tr
                  key={row.id ?? row.transaction_ref ?? idx}
                  className={onRowClick ? "fs-row-clickable" : ""}
                  onClick={onRowClick ? () => onRowClick(row) : undefined}
                >
                  {normalizedColumns.map((col) => (
                    <td
                      key={col.key}
                      className={col.align === "right" ? "fs-align-right" : ""}
                    >
                      {typeof col.render === "function" ? col.render(row) : (row[col.key] ?? "-")}
                    </td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
