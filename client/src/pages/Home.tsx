import { useState } from "react";
import {
  Button,
  Card,
  CardContent,
  CardHeader,
  CardTitle,
  Input,
  Label,
  Spinner,
  TextArea,
  TextField,
  FieldError,
} from "@heroui/react";
import { useApiClient } from "@/api/client";
import type { NoteInput } from "@/api/notes";
import { useNotes } from "@/hooks/useNotes";

/**
 * Hello-world page: greets the signed-in user and exercises the full stack
 * pattern (API client → hook → HeroUI components) with the demo notes
 * resource. Use this as the reference when adding new pages.
 */
export function Home() {
  const api = useApiClient();
  const { notes, isLoading, error, add, remove } = useNotes(api);
  const [title, setTitle] = useState("");
  const [content, setContent] = useState("");
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [formError, setFormError] = useState<string | null>(null);

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    if (!title.trim()) return;
    setFormError(null);
    setIsSubmitting(true);
    const input: NoteInput = { title: title.trim(), content };
    try {
      await add(input);
      setTitle("");
      setContent("");
    } catch (err) {
      setFormError(err instanceof Error ? err.message : "Something went wrong");
    } finally {
      setIsSubmitting(false);
    }
  }

  return (
    <div className="mx-auto flex w-full max-w-2xl flex-col gap-6">
      <section>
        <h1 className="text-3xl font-bold">Hello, world 👋</h1>
        <p className="mt-2 text-muted">
          The backend is running, the database is connected, and you are authenticated. This demo
          notes list shows the standard record pattern used throughout the app.
        </p>
      </section>

      <section aria-label="Add a note">
        <Card>
          <CardHeader>
            <CardTitle>Add a note</CardTitle>
          </CardHeader>
          <CardContent>
            <form
              onSubmit={(e) => {
                void handleSubmit(e);
              }}
              className="flex flex-col gap-4"
            >
              <TextField isRequired value={title} onChange={setTitle}>
                <Label>Title</Label>
                <Input placeholder="What is this note about?" />
                <FieldError />
              </TextField>
              <TextField value={content} onChange={setContent}>
                <Label>Content</Label>
                <TextArea placeholder="Optional details" rows={3} />
                <FieldError />
              </TextField>
              {formError && (
                <p className="rounded-md bg-danger-soft px-3 py-2 text-sm text-danger">
                  {formError}
                </p>
              )}
              <Button type="submit" variant="primary" isDisabled={isSubmitting}>
                {isSubmitting ? <Spinner size="sm" /> : null}
                Save note
              </Button>
            </form>
          </CardContent>
        </Card>
      </section>

      <section aria-label="Notes">
        <h2 className="mb-3 text-lg font-semibold">Notes</h2>
        {isLoading ? (
          <div className="flex justify-center py-8">
            <Spinner size="lg" />
          </div>
        ) : error ? (
          <p className="text-danger">{error.message}</p>
        ) : notes.length === 0 ? (
          <p className="text-muted">No notes yet — add your first one above.</p>
        ) : (
          <ul className="flex flex-col gap-3">
            {notes.map((note) => (
              <li key={note.id}>
                <Card>
                  <CardContent className="flex-row items-start justify-between gap-4">
                    <div className="min-w-0">
                      <p className="font-semibold">{note.title}</p>
                      {note.content && <p className="text-sm text-muted">{note.content}</p>}
                    </div>
                    <Button
                      variant="secondary"
                      size="sm"
                      aria-label={`Delete note ${note.title}`}
                      onPress={() => {
                        void remove(note.id);
                      }}
                    >
                      Delete
                    </Button>
                  </CardContent>
                </Card>
              </li>
            ))}
          </ul>
        )}
      </section>
    </div>
  );
}
