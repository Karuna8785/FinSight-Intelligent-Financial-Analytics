import { useAlertStream } from "../context/AlertStreamContext";
import { Icon } from "./Icons";

/**
 * Floating real-time WebSocket alert and feedback toast stack.
 */
export function ToastStack() {
  const { toasts, dismissToast } = useAlertStream();

  if (!toasts.length) {
    return null;
  }

  return (
    <div className="fs-toast-stack" role="status" aria-live="polite">
      {toasts.map((toast) => (
        <div key={toast.id} className={`fs-toast fs-toast--${toast.tone || "info"}`}>
          <div className="fs-toast__content">
            <strong>{toast.title}</strong>
            {toast.message && <p>{toast.message}</p>}
          </div>
          <button
            type="button"
            className="fs-icon-btn"
            onClick={() => dismissToast(toast.id)}
            aria-label="Dismiss notification"
          >
            <Icon name="close" size={14} />
          </button>
        </div>
      ))}
    </div>
  );
}
