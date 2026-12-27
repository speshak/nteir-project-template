import { describe, it, expect, vi, beforeEach } from "vitest";
import type { ApiClient } from "./client";
import { createNote, deleteNote, listNotes, updateNote } from "./notes";

function makeApiClient(): ApiClient {
  return {
    get: vi.fn().mockResolvedValue([{ id: "n1", title: "Hello", content: "" }]),
    post: vi.fn().mockResolvedValue({ id: "n1", title: "Hello", content: "" }),
    postForm: vi.fn(),
    put: vi.fn().mockResolvedValue({ id: "n1", title: "Updated", content: "" }),
    patch: vi.fn(),
    delete: vi.fn().mockResolvedValue(undefined),
  };
}

describe("notes API", () => {
  let api: ApiClient;

  beforeEach(() => {
    vi.clearAllMocks();
    api = makeApiClient();
  });

  it("listNotes GETs /notes", async () => {
    const notes = await listNotes(api);
    expect(api.get).toHaveBeenCalledWith("/notes");
    expect(notes).toHaveLength(1);
  });

  it("createNote POSTs the note input", async () => {
    const created = await createNote(api, { title: "Hello", content: "World" });
    expect(api.post).toHaveBeenCalledWith("/notes", { title: "Hello", content: "World" });
    expect(created.id).toBe("n1");
  });

  it("updateNote PUTs to the note path", async () => {
    await updateNote(api, "n1", { title: "Updated", content: "" });
    expect(api.put).toHaveBeenCalledWith("/notes/n1", { title: "Updated", content: "" });
  });

  it("deleteNote DELETEs the note path", async () => {
    await deleteNote(api, "n1");
    expect(api.delete).toHaveBeenCalledWith("/notes/n1");
  });
});
