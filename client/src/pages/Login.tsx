import { useState } from "react";
import { useNavigate, Navigate } from "react-router";
import { Button, Input, Label, TextField, FieldError, Surface, Spinner, Tabs } from "@heroui/react";
import { useAuth } from "@/auth/AuthContext";
import { localLogin, localRegister } from "@/api/auth";

export function Login() {
  const { storeToken, provider } = useAuth();
  const navigate = useNavigate();
  const [activeTab, setActiveTab] = useState<"login" | "register">("login");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [displayName, setDisplayName] = useState("");
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  if (provider && provider !== "local") {
    return <Navigate to="/" replace />;
  }

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setError(null);
    setIsLoading(true);
    try {
      const result =
        activeTab === "login"
          ? await localLogin(email, password)
          : await localRegister(email, password, displayName || undefined);
      storeToken?.(result.token);
      navigate("/");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Something went wrong");
    } finally {
      setIsLoading(false);
    }
  }

  return (
    <div className="flex min-h-screen items-center justify-center bg-background px-4">
      <div className="w-full max-w-md">
        <h1 className="mb-6 text-center text-3xl font-bold text-foreground">Template</h1>
        <Surface className="rounded-xl p-6 shadow-md">
          <Tabs
            selectedKey={activeTab}
            onSelectionChange={(key) => {
              setActiveTab(key as "login" | "register");
              setError(null);
            }}
          >
            <Tabs.List>
              <Tabs.Tab id="login">Sign In</Tabs.Tab>
              <Tabs.Tab id="register">Create Account</Tabs.Tab>
            </Tabs.List>
          </Tabs>

          <form
            onSubmit={(e) => {
              void handleSubmit(e);
            }}
            className="mt-4 flex flex-col gap-4"
          >
            {activeTab === "register" && (
              <TextField>
                <Label>Display Name</Label>
                <Input
                  placeholder="Your name"
                  value={displayName}
                  onChange={(e) => setDisplayName(e.target.value)}
                  autoComplete="name"
                />
              </TextField>
            )}
            <TextField isRequired>
              <Label>Email</Label>
              <Input
                type="email"
                placeholder="you@example.com"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                autoComplete="email"
              />
              <FieldError />
            </TextField>
            <TextField isRequired>
              <Label>Password</Label>
              <Input
                type="password"
                placeholder={activeTab === "register" ? "At least 8 characters" : "Your password"}
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                autoComplete={activeTab === "login" ? "current-password" : "new-password"}
              />
              <FieldError />
            </TextField>

            {error && (
              <p className="rounded-md bg-danger-soft px-3 py-2 text-sm text-danger">{error}</p>
            )}

            <Button type="submit" variant="primary" className="w-full" isDisabled={isLoading}>
              {isLoading ? <Spinner size="sm" /> : null}
              {activeTab === "login" ? "Sign In" : "Create Account"}
            </Button>
          </form>
        </Surface>
        <p className="mt-4 text-center text-xs text-muted">v{__APP_VERSION__}</p>
      </div>
    </div>
  );
}
