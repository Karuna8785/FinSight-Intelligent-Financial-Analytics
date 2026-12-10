import { useEffect, useState } from "react";

/**
 * Debounce rapidly changing input values such as search queries or thresholds.
 */
export function useDebouncedValue(value, delayMs = 280) {
  const [debounced, setDebounced] = useState(value);

  useEffect(() => {
    const timer = setTimeout(() => setDebounced(value), delayMs);
    return () => clearTimeout(timer);
  }, [value, delayMs]);

  return debounced;
}
