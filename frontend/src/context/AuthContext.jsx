import React, { createContext, useCallback, useContext, useEffect, useState } from "react";
import { api } from "../lib/api";

const AuthContext = createContext(null);
const STORAGE_KEY = "smartlearn.token";

export function AuthProvider({ children }) {
  const [token, setToken] = useState(() => localStorage.getItem(STORAGE_KEY));
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(true);

  const refreshUser = useCallback(async (activeToken) => {
    const t = activeToken || token;
    if (!t) {
      setUser(null);
      return null;
    }
    try {
      const me = await api.me(t);
      setUser(me);
      return me;
    } catch (err) {
      setToken(null);
      setUser(null);
      localStorage.removeItem(STORAGE_KEY);
      return null;
    }
  }, [token]);

  useEffect(() => {
    (async () => {
      if (token) await refreshUser(token);
      setLoading(false);
    })();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const login = useCallback(async (email, password) => {
    const { access_token } = await api.login(email, password);
    localStorage.setItem(STORAGE_KEY, access_token);
    setToken(access_token);
    const me = await refreshUser(access_token);
    return me;
  }, [refreshUser]);

  const register = useCallback(async (payload) => api.register(payload), []);

  const logout = useCallback(() => {
    localStorage.removeItem(STORAGE_KEY);
    setToken(null);
    setUser(null);
  }, []);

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
