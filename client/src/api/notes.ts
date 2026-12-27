/** Notes API — a demo resource showing the per-resource API module pattern. */

import type { ApiClient } from "./client";

export interface Note {
  id: string;
  user_id: string;
  title: string;
  content: string;
  created_at: string | null;
  updated_at: string | null;
}

export interface NoteInput {
  title: string;
  content: string;
}

export function listNotes(api: ApiClient): Promise<Note[]> {
  return api.get<Note[]>("/notes");
}

export function createNote(api: ApiClient, input: NoteInput): Promise<Note> {
  return api.post<Note>("/notes", input);
}

export function updateNote(api: ApiClient, id: string, input: NoteInput): Promise<Note> {
  return api.put<Note>(`/notes/${id}`, input);
}

export function deleteNote(api: ApiClient, id: string): Promise<void> {
  return api.delete(`/notes/${id}`);
}
