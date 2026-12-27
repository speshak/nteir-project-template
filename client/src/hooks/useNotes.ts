import { useCallback, useEffect, useState } from "react";
import type { ApiClient } from "@/api/client";
import { createNote, deleteNote, listNotes, type Note, type NoteInput } from "@/api/notes";

/**
 * Demo data-fetching hook for the notes resource: loads notes on mount and
 * exposes create/delete actions that keep the local state in sync.
 */
export function useNotes(api: ApiClient) {
  const [notes, setNotes] = useState<Note[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<Error | null>(null);

  const refresh = useCallback(async () => {
    setIsLoading(true);
    setError(null);
    try {
      setNotes(await listNotes(api));
    } catch (err) {
      setError(err instanceof Error ? err : new Error("Failed to load notes"));
    } finally {
      setIsLoading(false);
    }
  }, [api]);

  useEffect(() => {
    void refresh();
  }, [refresh]);

  const add = useCallback(
    async (input: NoteInput) => {
      const created = await createNote(api, input);
      setNotes((prev) => [created, ...prev]);
      return created;
    },
    [api]
  );

  const remove = useCallback(
    async (id: string) => {
      await deleteNote(api, id);
      setNotes((prev) => prev.filter((note) => note.id !== id));
    },
    [api]
  );

  return { notes, isLoading, error, refresh, add, remove };
}
