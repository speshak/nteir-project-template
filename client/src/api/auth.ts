/** Auth API calls — used to bootstrap the correct auth flow. */

export interface OidcAuthConfig {
  issuer: string;
  clientId: string;
  /** Audience to request/focus on; provider-specific (optional). */
  audience?: string;
}

export interface AuthConfig {
  /** "oauth" = generic OIDC/OAuth2 provider (Authentik, Keycloak, ...). */
  provider: "oauth" | "local";
  /** Provider-neutral OIDC config. */
  oauth?: OidcAuthConfig | null;
}

/**
 * Returns the OIDC config to use, or null when the remote provider config is
 * incomplete.
 */
export function resolveOidcConfig(cfg: AuthConfig): OidcAuthConfig | null {
  if (cfg.oauth && cfg.oauth.issuer && cfg.oauth.clientId) {
    return cfg.oauth;
  }
  return null;
}

export interface LocalAuthResponse {
  token: string;
  user: {
    id: string;
    email: string;
    display_name: string | null;
  };
}

export async function getAuthConfig(): Promise<AuthConfig> {
  const res = await fetch("/api/auth/config");
  if (!res.ok) throw new Error("Failed to fetch auth config");
  return res.json() as Promise<AuthConfig>;
}

export async function localLogin(email: string, password: string): Promise<LocalAuthResponse> {
  const res = await fetch("/api/auth/login", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ email, password }),
  });
  if (!res.ok) {
    const data = (await res.json().catch(() => ({}))) as { error?: string };
    throw new Error(data.error ?? "Login failed");
  }
  return res.json() as Promise<LocalAuthResponse>;
}

export async function localRegister(
  email: string,
  password: string,
  displayName?: string
): Promise<LocalAuthResponse> {
  const res = await fetch("/api/auth/register", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ email, password, display_name: displayName }),
  });
  if (!res.ok) {
    const data = (await res.json().catch(() => ({}))) as { error?: string };
    throw new Error(data.error ?? "Registration failed");
  }
  return res.json() as Promise<LocalAuthResponse>;
}
