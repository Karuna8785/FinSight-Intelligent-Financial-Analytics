import { useEffect } from "react";

/**
 * Bind global keyboard shortcuts (e.g. Ctrl/Cmd+K command palette, Escape close).
 */
export function useKeyboardShortcuts(handlers) {
  useEffect(() => {
    function onKeyDown(event) {
      const target = event.target;
      const isEditable =
        target &&
        (target.tagName === "INPUT" ||
          target.tagName === "TEXTAREA" ||
          target.tagName === "SELECT" ||
          target.isContentEditable);

      if ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === "k") {
        event.preventDefault();
        handlers.onCommandPalette?.();
        return;
      }

      if (event.key === "Escape") {
        handlers.onEscape?.();
        return;
      }

      if (!isEditable && typeof handlers.onShortcutKey === "function") {
        handlers.onShortcutKey(event);
      }
    }

    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [handlers]);
}
