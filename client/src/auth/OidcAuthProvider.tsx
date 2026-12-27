import { useCallback, useMemo, type ReactNode } from "react";
import { AuthProvider as OidcAuthProvider, useAuth as useOidcAuth } from "react-oidc-context";
import { InMemoryWebStorage, WebStorageStateStore, type User } from "oidc-client-ts";
import { isSilentRenewIframe, renewStateOf } from "./oidcUtils";
import { AuthContext, type AuthUser } from "./AuthContext";
import type { OidcAuthConfig } from "@/api/auth";

interface OidcAuthBridgeProps {
  /** Provider label exposed via AuthContext ("oauth" for remote providers). */
  providerLabel: "oauth";
  children: ReactNode;
}

/** Window (+margin) before expiry that triggers a silent renew on token use. */
const TOKEN_RENEW_MARGIN_SECONDS = 60;

/**
 * Bridges react-oidc-context to the unified AuthContext, keeping the same
 * provider-agnostic surface (getToken/login/logout) used by the rest of the
 * app. Tokens stay SDK-held/in-memory — they are never stored in
 * localStorage — and are silently renewed when close to expiry.
 */
export function OidcAuthBridge({ providerLabel, children }: OidcAuthBridgeProps) {
  const oidc = useOidcAuth();

  const getToken = useCallback(async () => {
    if (!oidc.isAuthenticated) throw new Error("Not authenticated");
    let user = oidc.user;
    const expiredSoon =
      !user?.access_token ||
      (user.expires_at !== undefined &&
        user.expires_at < Date.now() / 1000 + TOKEN_RENEW_MARGIN_SECONDS);
    if (expiredSoon) {
      try {
        const renewed = await oidc.signinSilent();
        user = renewed ?? oidc.user;
      } catch {
        // Silent renew can fail outright (e.g. the IdP blocks the third-
        // party iframe). Fail with explicit guidance instead of a bare
        // SDK error so pages surface something actionable.
        throw new Error(
          "Your session has expired and could not be renewed — reload the page to sign in again."
        );
      }
    }
    const token = user?.access_token;
    if (!token) throw new Error("No access token available");
    return token;
  }, [oidc]);

  const value = useMemo(
    () => ({
      isAuthenticated: oidc.isAuthenticated,
      isLoading: oidc.isLoading,
      user: oidc.isAuthenticated
        ? ({
            name: oidc.user?.profile.name,
            email: oidc.user?.profile.email,
          } satisfies AuthUser)
        : null,
      provider: providerLabel,
      getToken,
      login: (returnTo?: string) => {
        // signinRedirect() itself flips activeNavigator/isLoading, which
        // recreates this callback; while a sign-in navigator is already in
        // flight the caller (e.g. ProtectedRoute's login effect) still sees
        // an unauthenticated, non-loading user and would replay its
        // redirect.  Skip instead of queueing up repeated redirects.
        // activeNavigator holds the full method name (e.g. "signinRedirect").
        if (oidc.activeNavigator?.startsWith("signin")) return;
        void oidc.signinRedirect({
          redirect_uri: `${window.location.origin}/auth/callback`,
          state: { returnTo },
        });
      },
      logout: () => {
        void oidc.signoutRedirect({
          post_logout_redirect_uri: window.location.origin,
        });
      },
    }),
    [oidc, getToken, providerLabel]
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

interface OidcAuthProviderRootProps {
  oidcConfig: OidcAuthConfig;
  /** Navigate to the original destination (or "/") after sign-in completes. */
  onSigninComplete: (returnTo?: string) => void;
  children: ReactNode;
}

export function OidcAuthProviderRoot({
  oidcConfig,
  onSigninComplete,
  children,
}: OidcAuthProviderRootProps) {
  const handleSigninCallback = useCallback(
    (user: User | undefined) => {
      // The silent-renew iframe also lands here; navigating it is pointless
      // (and would confuse the parent window if allowed to bubble).
      if (isSilentRenewIframe()) return;
      onSigninComplete(renewStateOf(user).returnTo);
    },
    [onSigninComplete]
  );

  return (
    <OidcAuthProvider
      authority={oidcConfig.issuer}
      client_id={oidcConfig.clientId}
      redirect_uri={`${window.location.origin}/auth/callback`}
      // Same page serves the silent-renew iframe callback (the provider
      // auto-processes code/state params, including silent renewals).
      silent_redirect_uri={`${window.location.origin}/auth/callback`}
      post_logout_redirect_uri={window.location.origin}
      response_type="code"
      scope="openid profile email"
      // Only request a specific audience when one is configured
      // (Auth0 requires it; Authentik issues tokens for the client id).
      {...(oidcConfig.audience ? { extraQueryParams: { audience: oidcConfig.audience } } : {})}
      // Tokens are serialized into this store; back it with process memory
      // so access/ID tokens never land in sessionStorage (the library
      // default).  Sign-in/PKCE state keeps the short-lived browser-backed
      // store the library uses by default.
      userStore={new WebStorageStateStore({ store: new InMemoryWebStorage() })}
      automaticSilentRenew
      onSigninCallback={handleSigninCallback}
    >
      {children}
    </OidcAuthProvider>
  );
}
