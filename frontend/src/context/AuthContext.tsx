import React, { createContext, useContext, useState, useEffect } from 'react';
import { api } from '../api/client';
import { User } from '../types';
import i18n, { isLang, savedLang } from '../i18n';

interface AuthContextType {
  user: User | null;
  token: string | null;
  loading: boolean;
  login: (email: string, password: string) => Promise<void>;
  register: (fullName: string, email: string, password: string, role?: 'student' | 'teacher') => Promise<void>;
  logout: () => void;
  refreshUser: () => Promise<void>;
}

/** Тіл келісімі: браузерде нақты таңдау болса (localStorage) — сол сақталады және профильге жазылады;
 *  болмаса профильдегі тіл қолданылады. */
function syncLanguage(u: User) {
  const saved = savedLang();
  if (saved) {
    if (saved !== u.interface_lang) api.put('/profile', { interface_lang: saved }).catch(() => undefined);
  } else if (isLang(u.interface_lang)) {
    i18n.changeLanguage(u.interface_lang);
  }
}

const AuthContext = createContext<AuthContextType | undefined>(undefined);

export const AuthProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [user, setUser] = useState<User | null>(() => {
    const saved = localStorage.getItem('edutest_user');
    return saved ? JSON.parse(saved) : null;
  });
  const [token, setToken] = useState<string | null>(() => localStorage.getItem('edutest_token'));
  const [loading, setLoading] = useState<boolean>(true);

  const refreshUser = async () => {
    const t = localStorage.getItem('edutest_token');
    if (!t) {
      setLoading(false);
      return;
    }
    try {
      const res = await api.get<User>('/auth/me');
      syncLanguage(res.data);
      setUser(res.data);
      localStorage.setItem('edutest_user', JSON.stringify(res.data));
    } catch {
      localStorage.removeItem('edutest_token');
      localStorage.removeItem('edutest_user');
      setUser(null);
      setToken(null);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    refreshUser();
  }, []);

  const login = async (email: string, password: string) => {
    const res = await api.post('/auth/login', { email, password });
    localStorage.setItem('edutest_token', res.data.access_token);
    localStorage.setItem('edutest_user', JSON.stringify(res.data.user));
    setToken(res.data.access_token);
    syncLanguage(res.data.user);
    setUser(res.data.user);
  };

  const register = async (
    full_name: string,
    email: string,
    password: string,
    role: 'student' | 'teacher' = 'student'
  ) => {
    const res = await api.post('/auth/register', { full_name, email, password, role });
    localStorage.setItem('edutest_token', res.data.access_token);
    localStorage.setItem('edutest_user', JSON.stringify(res.data.user));
    setToken(res.data.access_token);
    syncLanguage(res.data.user);
    setUser(res.data.user);
  };

  const logout = () => {
    localStorage.removeItem('edutest_token');
    localStorage.removeItem('edutest_user');
    setToken(null);
    setUser(null);
  };

  return (
    <AuthContext.Provider value={{ user, token, loading, login, register, logout, refreshUser }}>
      {children}
    </AuthContext.Provider>
  );
};

export const useAuth = () => {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error('useAuth must be used inside AuthProvider');
  return ctx;
};
