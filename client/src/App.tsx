import { Routes, Route, Navigate, useLocation } from "react-router";
import { useEffect } from "react";
import { Spinner } from "@heroui/react";
import { useAuth } from "./auth/AuthContext";
import { useDarkMode } from "./hooks/useDarkMode";
import { Layout } from "./components/Layout/Layout";
import { Home } from "./pages/Home";
import { Login } from "./pages/Login";
import { OAuthCallback } from "./pages/OAuthCallback";

function ProtectedRoute({ children }: { children: React.ReactNode }) {
  const { isAuthenticated, isLoading, provider, login } = useAuth();
  const { pathname } = useLocation();

  // Remote OIDC providers ("oauth"): initiate the redirect sign-in flow
  // to the original destination.
  useEffect(() => {
    if (!isLoading && !isAuthenticated && provider && provider !== "local") {
      login?.(pathname);
    }
  }, [isLoading, isAuthenticated, provider, login, pathname]);

  if (isLoading) {
    return (
      <div className="flex h-screen items-center justify-center">
        <Spinner size="lg" />
      </div>
    );
  }

  if (!isAuthenticated) {
    if (provider === "local") {
      return <Navigate to="/login" replace />;
    }
    // Remote provider: login() is triggered via useEffect above while we wait
    return (
      <div className="flex h-screen items-center justify-center">
        <Spinner size="lg" />
      </div>
    );
  }

  return <>{children}</>;
}

export default function App() {
  useDarkMode();

  return (
    <Routes>
      <Route path="/login" element={<Login />} />
      <Route path="/auth/callback" element={<OAuthCallback />} />
      <Route
        path="/"
        element={
          <ProtectedRoute>
            <Layout />
          </ProtectedRoute>
        }
      >
        <Route index element={<Home />} />
      </Route>
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
}
