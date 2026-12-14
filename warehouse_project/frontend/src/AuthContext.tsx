import React, { createContext, useContext, useState, useEffect, useCallback } from "react";
import { useNavigate } from "react-router-dom";
import { User } from "./types";
import { api } from "./api";

interface AuthContextType {
  user: User | null;
  token: string | null;
  login: (login: string, password: string) => Promise<void>;
  logout: () => void;
  isAuthenticated: boolean;
  isAdmin: boolean;
}

const AuthContext = createContext<AuthContextType | undefined>(undefined);

function decodeJwtPayload(token: string): Record<string, unknown> {
  const parts = token.split(".");
  if (parts.length !== 3) throw new Error("Invalid token format");
  const raw = parts[1];
  const json = raw.replace(/-/g, "+").replace(/_/g, "/");
  const decoded = atob(json);
  return JSON.parse(decoded);
}

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [token, setToken] = useState<string | null>(null);
  const navigate = useNavigate();

  // Восстановление сессии при загрузке
  useEffect(() => {
    const storedToken = localStorage.getItem("token");
    const storedUser = localStorage.getItem("user");
    console.log("[Auth] Restore session - token:", !!storedToken, "user:", !!storedUser);

    if (storedToken && storedUser) {
      try {
        const payload = decodeJwtPayload(storedToken);
        const exp = (payload.exp as number) * 1000;
        if (Date.now() < exp) {
          setToken(storedToken);
          setUser(JSON.parse(storedUser));
          console.log("[Auth] Session restored");
        } else {
          console.log("[Auth] Token expired, clearing");
          localStorage.removeItem("token");
          localStorage.removeItem("user");
        }
      } catch (e) {
        console.error("[Auth] Failed to restore session:", e);
        localStorage.removeItem("token");
        localStorage.removeItem("user");
      }
    }
  }, []);

  const login = useCallback(async (loginValue: string, password: string) => {
    console.log("[Auth] Attempting login:", loginValue);

    try {
      const data = await api.login(loginValue, password);
      console.log("[Auth] API returned data:", data);

      if (!data.access_token) {
        throw new Error("Сервер не вернул токен");
      }

      const accessToken = data.access_token;

      // Сохраняем токен
      localStorage.setItem("token", accessToken);
      setToken(accessToken);
      console.log("[Auth] Token saved to localStorage, length:", accessToken.length);

      // Декодируем payload
      const payload = decodeJwtPayload(accessToken);
      console.log("[Auth] Decoded payload:", payload);

      const user: User = {
        id: Number(payload.sub),
        login: String(payload.login),
        full_name: String(payload.login),
        role: payload.role as "admin" | "worker",
        is_active: true,
      };

      setUser(user);
      localStorage.setItem("user", JSON.stringify(user));
      console.log("[Auth] Login complete, user:", user);
    } catch (err: unknown) {
      console.error("[Auth] Login failed:", err);
      throw err;
    }
  }, []);

  const logout = useCallback(() => {
    console.log("[Auth] Logging out");
    setToken(null);
    setUser(null);
    localStorage.removeItem("token");
    localStorage.removeItem("user");
    navigate("/login", { replace: true });
  }, [navigate]);

  return (
    <AuthContext.Provider
      value={{
        user,
        token,
        login,
        logout,
        isAuthenticated: !!token,
        isAdmin: user?.role === "admin",
      }}
    >
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const context = useContext(AuthContext);
  if (context === undefined) {
    throw new Error("useAuth must be used within an AuthProvider");
  }
  return context;
}
