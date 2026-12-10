import { useEffect } from "react";
import { Icon } from "./Icons";

/**
 * Right-hand slide-over inspector drawer for deep transaction, customer, or case analysis.
 */
export function Drawer({ open, title, subtitle = null, onClose, children, headerExtra = null, width = "md" }) {
  useEffect(() => {
    if (!open) return undefined;
    function onKey(event) {
      if (event.key === "Escape") {
        onClose?.();
      }
    }
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [open, onClose]);

  if (!open) {
    return null;
  }

  return (
    <div className="fs-drawer-backdrop" role="dialog" aria-modal="true" aria-label={title} onClick={onClose}>
      <aside className={`fs-drawer fs-drawer--${width}`} onClick={(e) => e.stopPropagation()}>
        <header className="fs-drawer__header">
          <div>
            {subtitle && <span className="eyebrow">{subtitle}</span>}
            <h3>{title}</h3>
          </div>
          <div className="fs-drawer__actions">
            {headerExtra}
            <button type="button" className="fs-icon-btn" onClick={onClose} aria-label="Close drawer">
              <Icon name="close" size={16} />
            </button>
          </div>
        </header>
        <div className="fs-drawer__body">{children}</div>
      </aside>
    </div>
  );
}
