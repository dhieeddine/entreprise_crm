import React, { createContext, useContext, useEffect, useState } from 'react';
import { User } from '../types';
import { authApi, clearStoredAuth, getStoredToken, getStoredUserRaw, setStoredAuth } from '../services/api';

interface AuthContextValue {
  user: User | null;
  loading: boolean;
  login: (email: string, password: string) => Promise<void>;
  logout: () => Promise<void>;
}

const AuthContext = createContext<AuthContextValue | undefined>(undefined);

export const AuthProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [user, setUser] = useState<User | null>(() => {
    const raw = getStoredUserRaw();
    if (!raw) return null;
    try {
      return JSON.parse(raw) as User;
    } catch {
      return null;
    }
  });
  const [loading, setLoading] = useState<boolean>(true);

  useEffect(() => {
    const token = getStoredToken();
    if (!token) {
      setLoading(false);
      return;
    }
    authApi
      .get<User>('/api/auth/me')
      .then((res) => {
        setUser(res.data);
        setStoredAuth(token, JSON.stringify(res.data));
      })
      .catch(() => {
        clearStoredAuth();
        setUser(null);
      })
      .finally(() => setLoading(false));
  }, []);

  const login = async (email: string, password: string) => {
    const res = await authApi.post<{ access_token: string; user: User }>('/api/auth/login', { email, password });
    setStoredAuth(res.data.access_token, JSON.stringify(res.data.user));
    setUser(res.data.user);
  };

  const logout = async () => {
    try {
      await authApi.post('/api/auth/logout');
    } catch {
      // Déconnexion locale garantie même si le service est indisponible
    }
    clearStoredAuth();
    setUser(null);
  };

  return <AuthContext.Provider value={{ user, loading, login, logout }}>{children}</AuthContext.Provider>;
};

export function useAuth(): AuthContextValue {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error('useAuth doit être utilisé dans un AuthProvider');
  return ctx;
}
