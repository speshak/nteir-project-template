import { describe, it, expect, vi, beforeEach } from "vitest";
import { getAuthConfig, localLogin, localRegister, resolveOidcConfig } from "./auth";

function makeResponse(body: unknown, ok = true, status = 200): Response {
  return {
    ok,
    status,
    json: vi.fn().mockResolvedValue(body),
  } as unknown as Response;
}

describe("getAuthConfig", () => {
  beforeEach(() => vi.resetAllMocks());

  it("returns auth config on success", async () => {
    vi.spyOn(globalThis, "fetch").mockResolvedValue(makeResponse({ provider: "local" }));

    const result = await getAuthConfig();

    expect(result).toEqual({ provider: "local" });
    expect(fetch).toHaveBeenCalledWith("/api/auth/config");
  });

  it("throws on non-ok response", async () => {
    vi.spyOn(globalThis, "fetch").mockResolvedValue(makeResponse({}, false, 500));

    await expect(getAuthConfig()).rejects.toThrow("Failed to fetch auth config");
  });
});

describe("localLogin", () => {
  beforeEach(() => vi.resetAllMocks());

  it("returns token and user on success", async () => {
    const mockResponse = {
      token: "jwt-token",
      user: { id: "u1", email: "test@example.com", display_name: "Test User" },
    };
    vi.spyOn(globalThis, "fetch").mockResolvedValue(makeResponse(mockResponse));

    const result = await localLogin("test@example.com", "password");

    expect(result).toEqual(mockResponse);
    expect(fetch).toHaveBeenCalledWith("/api/auth/login", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ email: "test@example.com", password: "password" }),
    });
  });

  it("throws with error message from JSON on failure", async () => {
    vi.spyOn(globalThis, "fetch").mockResolvedValue({
      ok: false,
      json: vi.fn().mockResolvedValue({ error: "Invalid credentials" }),
    } as unknown as Response);

    await expect(localLogin("bad@example.com", "wrong")).rejects.toThrow("Invalid credentials");
  });

  it("throws default message when JSON fails to parse on failure", async () => {
    vi.spyOn(globalThis, "fetch").mockResolvedValue({
      ok: false,
      json: vi.fn().mockRejectedValue(new Error("not json")),
    } as unknown as Response);

    await expect(localLogin("bad@example.com", "wrong")).rejects.toThrow("Login failed");
  });
});

describe("localRegister", () => {
  beforeEach(() => vi.resetAllMocks());

  it("posts email, password and display name", async () => {
    const mockResponse = {
      token: "jwt-token",
      user: { id: "u1", email: "new@example.com", display_name: "New" },
    };
    vi.spyOn(globalThis, "fetch").mockResolvedValue(makeResponse(mockResponse, true, 201));

    const result = await localRegister("new@example.com", "password", "New");

    expect(result).toEqual(mockResponse);
    expect(fetch).toHaveBeenCalledWith("/api/auth/register", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ email: "new@example.com", password: "password", display_name: "New" }),
    });
  });

  it("throws with error message from JSON on failure", async () => {
    vi.spyOn(globalThis, "fetch").mockResolvedValue({
      ok: false,
      json: vi.fn().mockResolvedValue({ error: "Email already registered" }),
    } as unknown as Response);

    await expect(localRegister("taken@example.com", "password")).rejects.toThrow(
      "Email already registered"
    );
  });
});

describe("resolveOidcConfig", () => {
  it("returns the oauth block when issuer and clientId are present", () => {
    const cfg = {
      provider: "oauth" as const,
      oauth: { issuer: "https://idp.example.com", clientId: "client" },
    };
    expect(resolveOidcConfig(cfg)).toEqual(cfg.oauth);
  });

  it("returns null when the oauth block is missing", () => {
    expect(resolveOidcConfig({ provider: "oauth" })).toBeNull();
  });

  it("returns null when issuer or clientId are missing", () => {
    expect(
      resolveOidcConfig({ provider: "oauth", oauth: { issuer: "", clientId: "" } })
    ).toBeNull();
  });
});
