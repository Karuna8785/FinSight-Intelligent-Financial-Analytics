import { useCallback, useState } from "react";

/**
 * Persist JSON-serializable state in localStorage (used for saved filter presets & view preferences).
 */
export function useLocalStorage(key, initialValue) {
  const [storedValue, setStoredValue] = useState(() => {
    try {
      const item = localStorage.getItem(key);
      return item !== null ? JSON.parse(item) : initialValue;
    } catch {
      return initialValue;
    }
  });

  const setValue = useCallback(
    (nextValue) => {
      setStoredValue((prev) => {
        const resolved = typeof nextValue === "function" ? nextValue(prev) : nextValue;
        try {
          localStorage.setItem(key, JSON.stringify(resolved));
        } catch {
          // Ignore storage quota failures
        }
        return resolved;
      });
    },
    [key]
  );

  return [storedValue, setValue];
}
