import { createContext, useCallback, useContext, useEffect, useMemo, useState } from "react";
import { registerUnauthorizedHandler } from "../api/client";
import { authApi } from "../api/endpoints";

const TOKEN_STORAGE_KEY = "finsight_token";
const USER_STORAGE_KEY = "finsight_user";

const AuthContext = createContext(null);

function readStoredUser() {
  try {
    const raw = localStorage.getItem(USER_STORAGE_KEY);
    return raw ? JSON.parse(raw) : null;
  } catch {
    return null;
  }
}

export function AuthProvider({ children }) {
  const [token, setToken] = useState(() => localStorage.getItem(TOKEN_STORAGE_KEY));
  const [user, setUser] = useState(() => readStoredUser());
  const [refreshing, setRefreshing] = useState(false);

  const logout = useCallback(() => {
    localStorage.removeItem(TOKEN_STORAGE_KEY);
    localStorage.removeItem(USER_STORAGE_KEY);
    setToken(null);
    setUser(null);
  }, []);

  const persistSession = useCallback((nextToken, nextUser) => {
    localStorage.setItem(TOKEN_STORAGE_KEY, nextToken);
    localStorage.setItem(USER_STORAGE_KEY, JSON.stringify(nextUser));
    setToken(nextToken);
    setUser(nextUser);
  }, []);

  useEffect(() => {
    registerUnauthorizedHandler(logout);
    return () => registerUnauthorizedHandler(null);
  }, [logout]);

  const refreshProfile = useCallback(async () => {
    if (!token) {
      return null;
    }
    setRefreshing(true);
    try {
      const profile = await authApi.me(token);
      localStorage.setItem(USER_STORAGE_KEY, JSON.stringify(profile));
      setUser(profile);
      return profile;
    } catch {
      return null;
    } finally {
      setRefreshing(false);
    }
  }, [token]);

  useEffect(() => {
    if (token && !user) {
      refreshProfile();
    }
  }, [token, user, refreshProfile]);

  const login = useCallback(
    async (identifier, password) => {
      const response = await authApi.login({ identifier, password });
      persistSession(response.access_token, response.user);
      return response.user;
    },
    [persistSession]
  );

  const register = useCallback(async (payload) => {
    return authApi.register(payload);
  }, []);

  const roleName = useMemo(() => String(user?.role_name || "").toLowerCase(), [user]);
  const isAdmin = roleName === "admin";
  const canWrite = roleName === "admin" || roleName === "analyst";
  const canAudit = roleName === "admin" || roleName === "auditor";

  const hasRole = useCallback(
    (...roles) => roles.map((r) => String(r).toLowerCase()).includes(roleName),
    [roleName]
  );

  const value = useMemo(
    () => ({
      token,
      user,
      roleName,
      isAuthenticated: Boolean(token),
      isAdmin,
      canWrite,
      canAudit,
      refreshing,
      login,
      register,
      logout,
      refreshProfile,
      persistSession,
      hasRole,
    }),
    [
      token,
      user,
      roleName,
      isAdmin,
      canWrite,
      canAudit,
      refreshing,
      login,
      register,
      logout,
      refreshProfile,
      persistSession,
      hasRole,
    ]
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) {
    throw new Error("useAuth must be used inside AuthProvider");
  }
  return ctx;
}
