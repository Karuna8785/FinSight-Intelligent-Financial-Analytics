import { useEffect, useMemo, useRef, useState } from "react";
import { Icon } from "./Icons";

/**
 * Ctrl/Cmd+K command palette for fast navigation and analyst workflows.
 */
export function CommandPalette({ open, onClose, commands = [] }) {
  const [query, setQuery] = useState("");
  const [selectedIndex, setSelectedIndex] = useState(0);
  const inputRef = useRef(null);

  useEffect(() => {
    if (open) {
      setQuery("");
      setSelectedIndex(0);
      setTimeout(() => inputRef.current?.focus(), 20);
    }
  }, [open]);

  const filtered = useMemo(() => {
    const q = query.trim().toLowerCase();
    if (!q) return commands;
    return commands.filter(
      (cmd) =>
        cmd.label.toLowerCase().includes(q) ||
        (cmd.category || "").toLowerCase().includes(q) ||
        (cmd.keywords || "").toLowerCase().includes(q)
    );
  }, [commands, query]);

  useEffect(() => {
    setSelectedIndex(0);
  }, [query]);

  if (!open) {
    return null;
  }

  function handleKeyDown(event) {
    if (event.key === "ArrowDown") {
      event.preventDefault();
      setSelectedIndex((prev) => (filtered.length ? (prev + 1) % filtered.length : 0));
    } else if (event.key === "ArrowUp") {
      event.preventDefault();
      setSelectedIndex((prev) =>
        filtered.length ? (prev - 1 + filtered.length) % filtered.length : 0
      );
    } else if (event.key === "Enter" && filtered[selectedIndex]) {
      event.preventDefault();
      filtered[selectedIndex].action();
      onClose();
    } else if (event.key === "Escape") {
      onClose();
    }
  }

  return (
    <div className="fs-overlay" onClick={onClose} role="dialog" aria-modal="true" aria-label="Command palette">
      <div className="fs-palette" onClick={(e) => e.stopPropagation()} onKeyDown={handleKeyDown}>
        <div className="fs-palette__input-row">
          <Icon name="search" size={16} />
          <input
            ref={inputRef}
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="Jump to module, run action, or search workflow..."
          />
          <kbd>ESC</kbd>
        </div>
        <div className="fs-palette__list">
          {filtered.length === 0 ? (
            <div className="fs-palette__empty">No matching commands</div>
          ) : (
            filtered.map((cmd, idx) => (
              <button
                key={cmd.id}
                type="button"
                className={`fs-palette__item ${idx === selectedIndex ? "is-selected" : ""}`}
                onClick={() => {
                  cmd.action();
                  onClose();
                }}
              >
                <div>
                  <strong>{cmd.label}</strong>
                  {cmd.category && <span>{cmd.category}</span>}
                </div>
                {cmd.shortcut && <kbd>{cmd.shortcut}</kbd>}
              </button>
            ))
          )}
        </div>
      </div>
    </div>
  );
}
