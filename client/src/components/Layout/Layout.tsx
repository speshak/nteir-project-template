import { useState } from "react";
import { Outlet } from "react-router";
import { Button, Separator } from "@heroui/react";
import { useAuth } from "@/auth/AuthContext";

/** Basic app shell: top header with the app name, user, and logout. */
export function Layout() {
  const { user, logout } = useAuth();
  const [loggingOut, setLoggingOut] = useState(false);

  function handleLogout() {
    setLoggingOut(true);
    logout();
  }

  return (
    <div className="flex min-h-screen flex-col bg-background text-foreground">
      <header className="flex items-center justify-between px-4 py-3 sm:px-8">
        <span className="text-lg font-bold">Template</span>
        <div className="flex items-center gap-3">
          <span className="text-sm text-muted">{user?.name ?? user?.email}</span>
          <Button variant="secondary" size="sm" onPress={handleLogout} isDisabled={loggingOut}>
            Log out
          </Button>
        </div>
      </header>
      <Separator />
      <main className="flex flex-1 flex-col px-4 py-6 sm:px-8">
        <Outlet />
      </main>
    </div>
  );
}
