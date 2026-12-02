"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useState, type FormEvent } from "react";

import { Button } from "@/components/ui/button";
import { Textarea } from "@/components/ui/textarea";
import { usePermissions } from "@/hooks/use-permissions";
import { errorMessage } from "@/lib/api-client";
import { addNote, deleteNote, listNotes } from "@/services/applications";

export function NoteList({ applicationId }: { applicationId: string }) {
  const { can } = usePermissions();
  const queryClient = useQueryClient();
  const key = ["notes", applicationId];
  const notes = useQuery({ queryKey: key, queryFn: () => listNotes(applicationId) });
  const [error, setError] = useState<string | null>(null);
  const refresh = () => queryClient.invalidateQueries({ queryKey: key });

  const add = useMutation({
    mutationFn: (content: string) => addNote(applicationId, content),
    onSuccess: refresh,
    onError: (e) => setError(errorMessage(e)),
  });
  const remove = useMutation({
    mutationFn: deleteNote,
    onSuccess: refresh,
    onError: (e) => setError(errorMessage(e)),
  });

  function onSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = event.currentTarget;
    const content = String(new FormData(form).get("content") ?? "").trim();
    if (!content) return;
    setError(null);
    add.mutate(content, { onSuccess: () => form.reset() });
  }

  const canModerate = can("members:manage");

  return (
    <div className="flex flex-col gap-3">
      {error && <p role="alert" className="text-xs text-destructive">{error}</p>}
      {notes.data?.length ? (
        <ul className="flex flex-col gap-2">
          {notes.data.map((n) => (
            <li key={n.id} className="rounded-lg bg-muted/50 px-3 py-2 text-sm">
              <p className="whitespace-pre-wrap">{n.content}</p>
              <p className="mt-1 flex items-center justify-between text-xs text-muted-foreground">
                <span>{n.author_email ?? "former member"} · {new Date(n.created_at).toLocaleString()}</span>
                {(n.can_edit || canModerate) && (
                  <button type="button" className="hover:text-destructive" onClick={() => remove.mutate(n.id)}>
                    Delete
                  </button>
                )}
              </p>
            </li>
          ))}
        </ul>
      ) : (
        !notes.isLoading && <p className="text-xs text-muted-foreground">No notes yet.</p>
      )}
      {can("candidates:write") && (
        <form onSubmit={onSubmit} className="flex flex-col gap-2">
          <label htmlFor={`note-${applicationId}`} className="sr-only">Add a note</label>
          <Textarea id={`note-${applicationId}`} name="content" rows={2} maxLength={5000} placeholder="Add a note for your team…" />
          <div>
            <Button type="submit" size="sm" variant="outline" disabled={add.isPending}>
              {add.isPending ? "Adding…" : "Add note"}
            </Button>
          </div>
        </form>
      )}
    </div>
  );
}
