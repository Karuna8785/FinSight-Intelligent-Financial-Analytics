import { createContext, useCallback, useContext, useEffect, useMemo, useRef, useState } from "react";
import { getAlertsWebSocketUrl } from "../api/client";
import { governanceApi } from "../api/endpoints";
import { useAuth } from "./AuthContext";

const AlertStreamContext = createContext(null);

export function AlertStreamProvider({ children }) {
  const { token, isAuthenticated } = useAuth();
  const [alerts, setAlerts] = useState([]);
  const [toasts, setToasts] = useState([]);
  const [wsStatus, setWsStatus] = useState("disconnected");
  const reconnectTimerRef = useRef(null);
  const wsRef = useRef(null);
  const attemptRef = useRef(0);

  const pushToast = useCallback((toast) => {
    const id = toast.id || `${Date.now()}-${Math.random().toString(36).slice(2, 8)}`;
    const item = {
      id,
      title: toast.title || "Notification",
      message: toast.message || "",
      tone: toast.tone || "info",
      createdAt: new Date().toISOString(),
    };
    setToasts((prev) => [item, ...prev].slice(0, 5));
    setTimeout(() => {
      setToasts((prev) => prev.filter((t) => t.id !== id));
    }, toast.durationMs || 5500);
  }, []);

  const dismissToast = useCallback((id) => {
    setToasts((prev) => prev.filter((t) => t.id !== id));
  }, []);

  const fetchAlerts = useCallback(async () => {
    if (!token) {
      setAlerts([]);
      return;
    }
    try {
      const list = await governanceApi.listAlerts(token);
      setAlerts(Array.isArray(list) ? list : []);
    } catch {
      // Keep existing alert state if polling fails transiently
    }
  }, [token]);

  useEffect(() => {
    if (!isAuthenticated) {
      setAlerts([]);
      setWsStatus("disconnected");
      return;
    }
    fetchAlerts();
  }, [isAuthenticated, fetchAlerts]);

  useEffect(() => {
    if (!isAuthenticated || typeof WebSocket === "undefined") {
      return undefined;
    }

    let cancelled = false;

    function connect() {
      if (cancelled) {
        return;
      }
      setWsStatus("connecting");
      try {
        const ws = new WebSocket(getAlertsWebSocketUrl());
        wsRef.current = ws;

        ws.onopen = () => {
          attemptRef.current = 0;
          setWsStatus("connected");
        };

        ws.onmessage = (event) => {
          try {
            const payload = JSON.parse(event.data);
            if (payload.type === "alert.created") {
              pushToast({
                title: payload.title || "New Financial Alert",
                message: payload.message || "",
                tone: payload.severity === "critical" || payload.severity === "high" ? "red" : "yellow",
              });
              fetchAlerts();
            } else if (payload.type === "alert.updated") {
              fetchAlerts();
            }
          } catch {
            // Ignore malformed socket frames
          }
        };

        ws.onerror = () => {
          setWsStatus("reconnecting");
        };

        ws.onclose = () => {
          if (cancelled) {
            return;
          }
          setWsStatus("reconnecting");
          const backoffMs = Math.min(15000, 1000 * Math.pow(2, attemptRef.current));
          attemptRef.current += 1;
          reconnectTimerRef.current = setTimeout(connect, backoffMs);
        };
      } catch {
        setWsStatus("disconnected");
      }
    }

    connect();

    return () => {
      cancelled = true;
      if (reconnectTimerRef.current) {
        clearTimeout(reconnectTimerRef.current);
      }
      if (wsRef.current) {
        wsRef.current.close();
      }
    };
  }, [isAuthenticated, fetchAlerts, pushToast]);

  const acknowledgeAlert = useCallback(
    async (alertId, statusValue = "acknowledged") => {
      if (!token) {
        return null;
      }
      const updated = await governanceApi.acknowledgeAlert(token, alertId, statusValue);
      setAlerts((prev) => prev.map((item) => (item.id === alertId ? updated : item)));
      pushToast({
        title: "Alert updated",
        message: `Alert #${alertId} marked as ${statusValue}.`,
        tone: "green",
      });
      return updated;
    },
    [token, pushToast]
  );

  const openAlertsCount = useMemo(
    () => alerts.filter((item) => item.status === "open").length,
    [alerts]
  );

  const value = useMemo(
    () => ({
      alerts,
      openAlertsCount,
      wsStatus,
      toasts,
      pushToast,
      dismissToast,
      refreshAlerts: fetchAlerts,
      acknowledgeAlert,
    }),
    [alerts, openAlertsCount, wsStatus, toasts, pushToast, dismissToast, fetchAlerts, acknowledgeAlert]
  );

  return <AlertStreamContext.Provider value={value}>{children}</AlertStreamContext.Provider>;
}

export function useAlertStream() {
  const ctx = useContext(AlertStreamContext);
  if (!ctx) {
    throw new Error("useAlertStream must be used inside AlertStreamProvider");
  }
  return ctx;
}
