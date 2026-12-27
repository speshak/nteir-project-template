import { useCallback, useEffect, useMemo, useState, type ReactNode } from "react";
import { decodeJwt } from "jose";
import { AuthContext, type AuthUser } from "./AuthContext";

const TOKEN_KEY = "template_local_token";

interface LocalAuthProviderProps {
  children: ReactNode;
}

function parseToken(token: string): AuthUser | null {
  try {
    const payload = decodeJwt(token);
    const now = Math.floor(Date.now() / 1000);
    if (typeof payload.exp === "number" && payload.exp < now) return null;
    return {
      name: typeof payload.name === "string" ? payload.name : undefined,
      email: typeof payload.email === "string" ? payload.email : undefined,
    };
  } catch {
    return null;
  }
}

export function LocalAuthProvider({ children }: LocalAuthProviderProps) {
  const [token, setToken] = useState<string | null>(() => {
    const stored = localStorage.getItem(TOKEN_KEY);
    if (!stored) return null;
    return parseToken(stored) ? stored : null;
  });

  useEffect(() => {
    if (token) {
      localStorage.setItem(TOKEN_KEY, token);
    } else {
      localStorage.removeItem(TOKEN_KEY);
    }
  }, [token]);

  const user = useMemo(() => (token ? parseToken(token) : null), [token]);

  const getToken = useCallback(async () => {
    if (!token) throw new Error("Not authenticated");
    return token;
  }, [token]);

  const logout = useCallback(() => setToken(null), []);

  const value = useMemo(
    () => ({
      isAuthenticated: !!token && !!user,
      isLoading: false,
      user,
      provider: "local" as const,
      getToken,
      logout,
      storeToken: setToken,
    }),
    [token, user, getToken, logout]
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}
