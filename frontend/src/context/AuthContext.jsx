import React, { createContext, useCallback, useContext, useEffect, useRef, useState } from "react";
import { api } from "../lib/api";

const AuthContext = createContext(null);

const ACCESS_TOKEN_KEY  = "smartlearn.token";
const REFRESH_TOKEN_KEY = "smartlearn.refresh_token";

// Renouvelle l'access token 2 minutes avant son expiration
// Access token = 60 min → on renouvelle à t=58 min
const REFRESH_MARGIN_MS = 2 * 60 * 1000;  // 2 minutes
const ACCESS_TOKEN_TTL_MS = 60 * 60 * 1000; // 60 minutes (doit correspondre à JWT_EXPIRE_MINUTES)

export function AuthProvider({ children }) {
  const [token, setToken]   = useState(() => localStorage.getItem(ACCESS_TOKEN_KEY));
  const [user,  setUser]    = useState(null);
  const [loading, setLoading] = useState(true);

  // Ref pour le timer de refresh automatique
  const refreshTimerRef = useRef(null);

  // ── Helpers de stockage ──────────────────────────────────────────────────
  const saveTokens = useCallback((accessToken, refreshToken) => {
    localStorage.setItem(ACCESS_TOKEN_KEY,  accessToken);
    localStorage.setItem(REFRESH_TOKEN_KEY, refreshToken);
    setToken(accessToken);
  }, []);

  const clearTokens = useCallback(() => {
    localStorage.removeItem(ACCESS_TOKEN_KEY);
    localStorage.removeItem(REFRESH_TOKEN_KEY);
    setToken(null);
    setUser(null);
    if (refreshTimerRef.current) {
      clearTimeout(refreshTimerRef.current);
      refreshTimerRef.current = null;
    }
  }, []);

  // ── Refresh automatique ──────────────────────────────────────────────────
  const scheduleTokenRefresh = useCallback(() => {
    if (refreshTimerRef.current) clearTimeout(refreshTimerRef.current);

    // Planifier le refresh 2 minutes avant l'expiration de l'access token
    const delay = ACCESS_TOKEN_TTL_MS - REFRESH_MARGIN_MS;
    refreshTimerRef.current = setTimeout(async () => {
      const storedRefresh = localStorage.getItem(REFRESH_TOKEN_KEY);
      if (!storedRefresh) { clearTokens(); return; }

      try {
        const data = await api.refreshToken(storedRefresh);
        if (data?.access_token && data?.refresh_token) {
          saveTokens(data.access_token, data.refresh_token);
          scheduleTokenRefresh(); // Planifier le prochain refresh
        } else {
          clearTokens();
        }
      } catch {
        // Refresh token expiré ou invalide → déconnexion propre
        clearTokens();
      }
    }, delay);
  }, [clearTokens, saveTokens]);

  // ── Charger l'utilisateur depuis /auth/me ────────────────────────────────
  const refreshUser = useCallback(async (activeToken) => {
    const t = activeToken || token;
    if (!t) { setUser(null); return null; }
    try {
      const me = await api.me(t);
      setUser(me);
      return me;
    } catch (err) {
      // Si 401 : tenter un refresh automatique avant de déconnecter
      if (err?.status === 401) {
        const storedRefresh = localStorage.getItem(REFRESH_TOKEN_KEY);
        if (storedRefresh) {
          try {
            const data = await api.refreshToken(storedRefresh);
            if (data?.access_token) {
              saveTokens(data.access_token, data.refresh_token);
              const me = await api.me(data.access_token);
              setUser(me);
              return me;
            }
          } catch {
            // Refresh échoué aussi → déconnexion
          }
        }
      }
      clearTokens();
      return null;
    }
  }, [token, clearTokens, saveTokens]);

  // ── Initialisation au montage ────────────────────────────────────────────
  useEffect(() => {
    (async () => {
      if (token) {
        await refreshUser(token);
        scheduleTokenRefresh();
      }
      setLoading(false);
    })();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  // Nettoyage du timer à l'unmount
  useEffect(() => {
    return () => {
      if (refreshTimerRef.current) clearTimeout(refreshTimerRef.current);
    };
  }, []);

  // ── Actions publiques ────────────────────────────────────────────────────
  const login = useCallback(async (email, password) => {
    const data = await api.login(email, password);
    saveTokens(data.access_token, data.refresh_token);
    const me = await refreshUser(data.access_token);
    scheduleTokenRefresh();
    return me;
  }, [refreshUser, saveTokens, scheduleTokenRefresh]);

  const register = useCallback(async (payload) => api.register(payload), []);

  const logout = useCallback(() => {
    clearTokens();
  }, [clearTokens]);

  const value = {
    token,
    user,
    loading,
    isAuthenticated: Boolean(token && user),
    login,
    register,
    logout,
    refreshUser,
  };

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth doit être utilisé dans un <AuthProvider>");
  return ctx;
}
