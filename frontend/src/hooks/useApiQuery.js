import { useCallback, useEffect, useRef, useState } from "react";

/**
 * Reusable query hook for FinSight API calls with silent refresh support.
 */
export function useApiQuery(queryFn, deps = [], { enabled = true, initialData = null } = {}) {
  const [data, setData] = useState(initialData);
  const [loading, setLoading] = useState(Boolean(enabled));
  const [error, setError] = useState("");
  const queryRef = useRef(queryFn);
  queryRef.current = queryFn;

  const execute = useCallback(async ({ silent = false } = {}) => {
    if (!enabled) {
      return null;
    }
    if (!silent) {
      setLoading(true);
    }
    setError("");
    try {
      const result = await queryRef.current();
      setData(result);
      return result;
    } catch (err) {
      setError(err?.message || "Failed to load data.");
      return null;
    } finally {
      setLoading(false);
    }
  }, [enabled]);

  useEffect(() => {
    if (enabled) {
      execute();
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [enabled, execute, ...deps]);

  return {
    data,
    setData,
    loading,
    error,
    refetch: execute,
  };
}
