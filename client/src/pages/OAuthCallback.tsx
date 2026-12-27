import { Spinner } from "@heroui/react";

/**
 * Landing page for the OIDC sign-in redirect callback
 * (also used as the silent-renew redirect target).
 *
 * The generic OIDC client (react-oidc-context) automatically processes the
 * code/state parameters when this page loads and exchanges them for tokens.
 * We simply show a loading spinner while that happens; when sign-in
 * completes, `onSigninCallback` (defined in OidcAuthProvider) navigates the
 * user to their intended destination.
 */
export function OAuthCallback() {
  return (
    <div className="flex h-screen items-center justify-center">
      <Spinner size="lg" />
    </div>
  );
}
