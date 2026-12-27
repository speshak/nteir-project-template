import { describe, it, expect, vi } from "vitest";
import { renderHook, waitFor, act } from "@testing-library/react";
import type { ApiClient } from "@/api/client";
import { useNotes } from "./useNotes";

function makeApiClient(): ApiClient {
  return {
    get: vi.fn().mockResolvedValue([{ id: "n1", title: "Hello", content: "" }]),
    post: vi.fn().mockResolvedValue({ id: "n2", title: "New", content: "" }),
    postForm: vi.fn(),
    put: vi.fn(),
    patch: vi.fn(),
    delete: vi.fn().mockResolvedValue(undefined),
  };
}

describe("useNotes", () => {
  it("loads notes on mount", async () => {
    const api = makeApiClient();
    const { result } = renderHook(() => useNotes(api));

    await waitFor(() => expect(result.current.isLoading).toBe(false));
    expect(result.current.notes).toHaveLength(1);
    expect(result.current.error).toBeNull();
  });

  it("surfaces load errors", async () => {
    const api = makeApiClient();
    (api.get as ReturnType<typeof vi.fn>).mockRejectedValue(new Error("boom"));
    const { result } = renderHook(() => useNotes(api));

    await waitFor(() => expect(result.current.isLoading).toBe(false));
    expect(result.current.error?.message).toBe("boom");
  });

  it("add() prepends the created note", async () => {
    const api = makeApiClient();
    const { result } = renderHook(() => useNotes(api));
    await waitFor(() => expect(result.current.isLoading).toBe(false));

    await act(async () => {
      await result.current.add({ title: "New", content: "" });
    });

    expect(result.current.notes.map((n) => n.id)).toEqual(["n2", "n1"]);
  });

  it("remove() drops the deleted note", async () => {
    const api = makeApiClient();
    const { result } = renderHook(() => useNotes(api));
    await waitFor(() => expect(result.current.isLoading).toBe(false));

    await act(async () => {
      await result.current.remove("n1");
    });

    expect(api.delete).toHaveBeenCalledWith("/notes/n1");
    expect(result.current.notes).toHaveLength(0);
  });
});
