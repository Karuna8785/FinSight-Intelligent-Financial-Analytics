import { useEffect } from "react";
import { Icon } from "./Icons";

/**
 * Accessible modal dialog with backdrop dismiss and Escape key handling.
 */
export function Modal({ open, title, subtitle = null, onClose, children, footer = null, size = "md" }) {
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
    <div className="fs-overlay" role="dialog" aria-modal="true" aria-label={title} onClick={onClose}>
      <div className={`fs-modal fs-modal--${size}`} onClick={(e) => e.stopPropagation()}>
        <header className="fs-modal__header">
          <div>
            {subtitle && <span className="eyebrow">{subtitle}</span>}
            <h3>{title}</h3>
          </div>
          <button type="button" className="fs-icon-btn" onClick={onClose} aria-label="Close modal">
            <Icon name="close" size={16} />
          </button>
        </header>
        <div className="fs-modal__body">{children}</div>
        {footer && <footer className="fs-modal__footer">{footer}</footer>}
      </div>
    </div>
  );
}
