import { useEffect, useState, type ReactNode } from "react";
import { useNavigate } from "react-router";
import { Spinner } from "@heroui/react";
import { getAuthConfig, resolveOidcConfig, type AuthConfig } from "@/api/auth";
import { OidcAuthBridge, OidcAuthProviderRoot } from "./OidcAuthProvider";
import { LocalAuthProvider } from "./LocalAuthProvider";

interface AuthProviderProps {
  children: ReactNode;
}

/**
 * Smart auth provider that queries /api/auth/config on startup to determine
 * whether to use a generic OIDC provider (Authentik, Auth0, ...) or local
 * authentication.
 */
export function AuthProvider({ children }: AuthProviderProps) {
  const [authConfig, setAuthConfig] = useState<AuthConfig | null>(null);
  const [configError, setConfigError] = useState(false);
  const navigate = useNavigate();

  useEffect(() => {
    getAuthConfig()
      .then((cfg) => setAuthConfig(cfg))
      .catch(() => setConfigError(true));
  }, []);

  if (configError) {
    return (
      <div className="flex h-screen items-center justify-center text-red-600">
        Failed to load auth configuration. Is the server running?
      </div>
    );
  }

  if (authConfig === null) {
    return (
      <div className="flex h-screen items-center justify-center">
        <Spinner size="lg" />
      </div>
    );
  }

  const content =
    authConfig.provider === "local" ? (
      <LocalAuthProvider>{children}</LocalAuthProvider>
    ) : (
      (() => {
        const oidcConfig = resolveOidcConfig(authConfig);
        if (!oidcConfig) {
          return (
            <div className="flex h-screen items-center justify-center text-red-600">
              Auth configuration is incomplete: the server did not provide OIDC settings.
            </div>
          );
        }
        // Handle the sign-in redirect callback: navigate back to the original
        // destination carried in the sign-in state (or "/").
        const onSigninComplete = (returnTo?: string) => {
          navigate(returnTo ?? "/", { replace: true });
        };
        return (
          <OidcAuthProviderRoot oidcConfig={oidcConfig} onSigninComplete={onSigninComplete}>
            <OidcAuthBridge providerLabel={authConfig.provider}>{children}</OidcAuthBridge>
          </OidcAuthProviderRoot>
        );
      })()
    );

  return <>{content}</>;
}
