"use client";

import { createContext, useContext, useEffect, useState } from "react";
import { api, ensureCsrf, toApiError } from "./api";
import type { User } from "./types";

type AuthState = {
  user: User | null;
  loading: boolean;
  login: (email: string, password: string) => Promise<User>;
  register: (email: string, password: string, fullName: string) => Promise<User>;
  logout: () => Promise<void>;
  setUser: (user: User) => void;
};

const AuthContext = createContext<AuthState | null>(null);

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    (async () => {
      try {
        await ensureCsrf();
        const { data } = await api.get<User>("/auth/me/");
        setUser(data);
      } catch {
        setUser(null);
      } finally {
        setLoading(false);
      }
    })();
  }, []);

  async function login(email: string, password: string) {
    await ensureCsrf();
    try {
      const { data } = await api.post<User>("/auth/login/", { email, password });
      setUser(data);
      return data;
    } catch (err) {
      throw toApiError(err);
    }
  }

  async function register(email: string, password: string, fullName: string) {
    await ensureCsrf();
    try {
      const { data } = await api.post<User>("/auth/register/", {
        email,
        password,
        full_name: fullName,
      });
      setUser(data);
      return data;
    } catch (err) {
      throw toApiError(err);
    }
  }

  async function logout() {
    // Always clear local auth state, even if the server call fails (already logged
    // out, network blip, etc.) — logout must never reject and leave the app stuck.
    try {
      await api.post("/auth/logout/");
    } catch {
      /* ignore — local sign-out below is what matters */
    }
    setUser(null);
  }

  return (
    <AuthContext.Provider value={{ user, loading, login, register, logout, setUser }}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth(): AuthState {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be used within AuthProvider");
  return ctx;
}
