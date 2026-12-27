import { describe, it, expect, vi, beforeEach } from "vitest";
import { createApiClient } from "./client";

const mockGetToken = vi.fn().mockResolvedValue("test-token");

function makeResponse(body: unknown, status = 200, ok = true): Response {
  return {
    ok,
    status,
    json: vi.fn().mockResolvedValue(body),
  } as unknown as Response;
}

describe("createApiClient", () => {
  beforeEach(() => {
    vi.resetAllMocks();
    mockGetToken.mockResolvedValue("test-token");
  });

  it("GET sends correct headers and URL", async () => {
    const fetchSpy = vi.spyOn(globalThis, "fetch").mockResolvedValue(makeResponse({ data: 1 }));
    const client = createApiClient(mockGetToken);

    await client.get("/notes");

    expect(fetchSpy).toHaveBeenCalledWith("/api/notes", {
      method: "GET",
      headers: {
        "Content-Type": "application/json",
        Authorization: "Bearer test-token",
      },
      body: undefined,
    });
  });

  it("POST sends body as JSON", async () => {
    const fetchSpy = vi.spyOn(globalThis, "fetch").mockResolvedValue(makeResponse({ id: "1" }));
    const client = createApiClient(mockGetToken);

    await client.post("/notes", { title: "Hello" });

    expect(fetchSpy).toHaveBeenCalledWith("/api/notes", {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        Authorization: "Bearer test-token",
      },
      body: JSON.stringify({ title: "Hello" }),
    });
  });

  it("PUT sends body as JSON", async () => {
    const fetchSpy = vi.spyOn(globalThis, "fetch").mockResolvedValue(makeResponse({ id: "1" }));
    const client = createApiClient(mockGetToken);

    await client.put("/notes/1", { title: "Updated" });

    expect(fetchSpy).toHaveBeenCalledWith(
      "/api/notes/1",
      expect.objectContaining({ method: "PUT" })
    );
  });

  it("POST form sends FormData without JSON content type", async () => {
    const fetchSpy = vi.spyOn(globalThis, "fetch").mockResolvedValue(makeResponse({ id: "1" }));
    const client = createApiClient(mockGetToken);
    const formData = new FormData();
    formData.append("name", "value");

    await client.postForm("/notes/1/attachment", formData);

    expect(fetchSpy).toHaveBeenCalledWith("/api/notes/1/attachment", {
      method: "POST",
      headers: {
        Authorization: "Bearer test-token",
      },
      body: formData,
    });
  });

  it("PATCH sends body as JSON", async () => {
    const fetchSpy = vi.spyOn(globalThis, "fetch").mockResolvedValue(makeResponse({ id: "1" }));
    const client = createApiClient(mockGetToken);

    await client.patch("/notes/1", { title: "Patched" });

    expect(fetchSpy).toHaveBeenCalledWith(
      "/api/notes/1",
      expect.objectContaining({ method: "PATCH" })
    );
  });

  it("DELETE sends request without body", async () => {
    const fetchSpy = vi.spyOn(globalThis, "fetch").mockResolvedValue(makeResponse(null, 204, true));
    const client = createApiClient(mockGetToken);

    await client.delete("/notes/1");

    expect(fetchSpy).toHaveBeenCalledWith(
      "/api/notes/1",
      expect.objectContaining({ method: "DELETE" })
    );
  });

  it("returns undefined for 204 responses", async () => {
    vi.spyOn(globalThis, "fetch").mockResolvedValue(makeResponse(null, 204, true));
    const client = createApiClient(mockGetToken);

    const result = await client.delete("/notes/1");

    expect(result).toBeUndefined();
  });

  it("throws error with HTTP status on non-ok response without JSON error", async () => {
    vi.spyOn(globalThis, "fetch").mockResolvedValue({
      ok: false,
      status: 500,
      json: vi.fn().mockRejectedValue(new Error("not json")),
    } as unknown as Response);
    const client = createApiClient(mockGetToken);

    await expect(client.get("/notes")).rejects.toThrow("HTTP 500");
  });

  it("throws error with message from JSON error response", async () => {
    vi.spyOn(globalThis, "fetch").mockResolvedValue({
      ok: false,
      status: 404,
      json: vi.fn().mockResolvedValue({ error: "Note not found" }),
    } as unknown as Response);
    const client = createApiClient(mockGetToken);

    await expect(client.get("/notes/999")).rejects.toThrow("Note not found");
  });

  it("throws ApiError with the HTTP status code", async () => {
    const { ApiError } = await import("./errors");
    vi.spyOn(globalThis, "fetch").mockResolvedValue({
      ok: false,
      status: 409,
      json: vi.fn().mockResolvedValue({ error: "Conflict" }),
    } as unknown as Response);
    const client = createApiClient(mockGetToken);

    try {
      await client.get("/notes/1");
      expect.fail("Should have thrown");
    } catch (err) {
      expect(err).toBeInstanceOf(ApiError);
      expect((err as InstanceType<typeof ApiError>).status).toBe(409);
    }
  });

  it("returns parsed JSON response on success", async () => {
    const payload = { id: "1", title: "Hello" };
    vi.spyOn(globalThis, "fetch").mockResolvedValue(makeResponse(payload));
    const client = createApiClient(mockGetToken);

    const result = await client.get<typeof payload>("/notes/1");

    expect(result).toEqual(payload);
  });
});
