import { createContext, useContext } from "react";

export interface AuthUser {
  name?: string;
  email?: string;
}

export interface AuthContextValue {
  isAuthenticated: boolean;
  isLoading: boolean;
  user: AuthUser | null;
  provider: "oauth" | "local" | null;
  getToken: () => Promise<string>;
  logout: () => void;
  /** Initiates the login flow for remote OIDC providers (redirect sign-in). Not used for local auth (Login page handles it). */
  login?: (returnTo?: string) => void;
  /** Only set in local auth mode — stores a new JWT token (used by Login page). */
  storeToken?: (token: string) => void;
}

export const AuthContext = createContext<AuthContextValue>({
  isAuthenticated: false,
  isLoading: true,
  user: null,
  provider: null,
  getToken: () => Promise.reject(new Error("Auth not initialized")),
  logout: () => {},
});

export function useAuth(): AuthContextValue {
  return useContext(AuthContext);
}
