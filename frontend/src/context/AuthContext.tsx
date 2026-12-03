import React, { createContext, useContext, useEffect, useState } from 'react';
import { apiRequest } from '../lib/api';

export interface User {
  id: number;
  email: string;
  full_name: string;
  phone?: string;
  role: 'customer' | 'restaurant_admin' | 'kitchen_staff' | 'delivery_partner' | 'super_admin';
  permissions: string[];
  is_active: boolean;
}

interface AuthContextType {
  user: User | null;
  loading: boolean;
  login: (email: string, password: string) => Promise<User>;
  register: (payload: { email: string; full_name: string; phone?: string; password: string; role?: string }) => Promise<User>;
  logout: () => Promise<void>;
}

const AuthContext = createContext<AuthContextType | undefined>(undefined);

export const AuthProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [user, setUser] = useState<User | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const token = localStorage.getItem('ff_access_token');
    if (!token) {
      setLoading(false);
      return;
    }
    apiRequest<User>('/auth/me')
      .then((u) => setUser(u))
      .catch(() => {
        localStorage.removeItem('ff_access_token');
        localStorage.removeItem('ff_refresh_token');
      })
      .finally(() => setLoading(false));
  }, []);

  const login = async (email: string, password: string) => {
    const res = await apiRequest<{ access_token: string; refresh_token: string; user: User }>('/auth/login', {
      method: 'POST',
      body: JSON.stringify({ email, password }),
    });
    localStorage.setItem('ff_access_token', res.access_token);
    localStorage.setItem('ff_refresh_token', res.refresh_token);
    setUser(res.user);
    return res.user;
  };

  const register = async (payload: { email: string; full_name: string; phone?: string; password: string; role?: string }) => {
    const res = await apiRequest<{ access_token: string; refresh_token: string; user: User }>('/auth/register', {
      method: 'POST',
      body: JSON.stringify(payload),
    });
    localStorage.setItem('ff_access_token', res.access_token);
    localStorage.setItem('ff_refresh_token', res.refresh_token);
    setUser(res.user);
    return res.user;
  };

  const logout = async () => {
    try {
      await apiRequest('/auth/logout', { method: 'POST' });
    } catch {
      // Ignore network errors during logout
    }
    localStorage.removeItem('ff_access_token');
    localStorage.removeItem('ff_refresh_token');
    setUser(null);
  };

  return (
    <AuthContext.Provider value={{ user, loading, login, register, logout }}>
      {children}
    </AuthContext.Provider>
  );
};

export const useAuth = () => {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error('useAuth must be used inside AuthProvider');
  return ctx;
};
