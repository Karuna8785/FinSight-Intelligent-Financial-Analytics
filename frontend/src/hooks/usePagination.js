import { useCallback, useState } from "react";

/**
 * Manage page and pageSize state with automatic reset on filter updates.
 */
export function usePagination(initialPageSize = 20) {
  const [page, setPage] = useState(1);
  const [pageSize, setPageSize] = useState(initialPageSize);

  const resetPage = useCallback(() => setPage(1), []);

  const changePageSize = useCallback((nextSize) => {
    setPageSize(Number(nextSize) || 20);
    setPage(1);
  }, []);

  return {
    page,
    pageSize,
    setPage,
    setPageSize: changePageSize,
    resetPage,
  };
}
