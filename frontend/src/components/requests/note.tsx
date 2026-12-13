"use client";

import { useRouter } from "next/navigation";
import { useState } from "react";

import { Button } from "@/components/ui/button";
import { Textarea } from "@/components/ui/textarea";
import { formatCreatedAt } from "@/lib/labels";
import { sendChange } from "@/lib/request-client";
import type { RequestNote } from "@/types/api";

/** One note, which can be edited in place or deleted after confirming. */
export function Note({ requestId, note }: { requestId: number; note: RequestNote }) {
  const router = useRouter();
  const [mode, setMode] = useState<"view" | "edit" | "delete">("view");
  const [content, setContent] = useState(note.content);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  function open(next: "view" | "edit" | "delete") {
    setContent(note.content);
    setError(null);
    setMode(next);
  }

  async function send(method: "PATCH" | "DELETE", body?: object) {
    setBusy(true);
    const failure = await sendChange(requestId, method, `/notes/${note.id}`, body);
    setBusy(false);
    setError(failure);
    if (!failure) {
      setMode("view");
      router.refresh();
    }
  }

  return (
    <div className="flex flex-col gap-1">
      <div className="flex flex-wrap items-center gap-1">
        <time className="mr-auto text-xs text-muted-foreground">
          {formatCreatedAt(note.created_at)}
        </time>
        {mode === "view" && (
          <>
            <Button size="xs" variant="ghost" onClick={() => open("edit")}>
              Edit
            </Button>
            <Button size="xs" variant="ghost" onClick={() => open("delete")}>
              Delete
            </Button>
          </>
        )}
      </div>

      {mode === "edit" ? (
        <form
          className="flex flex-col items-start gap-2"
          onSubmit={(event) => {
            event.preventDefault();
            void send("PATCH", { content });
          }}
        >
          <Textarea
            autoFocus
            aria-label="Edit note"
            maxLength={5000}
            value={content}
            disabled={busy}
            onChange={(event) => setContent(event.target.value)}
          />
          <div className="flex gap-2">
            <Button type="submit" size="sm" disabled={busy || !content.trim()}>
              Save
            </Button>
            <Button size="sm" variant="ghost" disabled={busy} onClick={() => open("view")}>
              Cancel
            </Button>
          </div>
        </form>
      ) : (
        <p className="break-words whitespace-pre-wrap">{note.content}</p>
      )}

      {mode === "delete" && (
        <div className="flex flex-wrap items-center gap-2">
          <span>Delete this note for good?</span>
          <Button
            autoFocus
            size="sm"
            variant="destructive"
            disabled={busy}
            onClick={() => send("DELETE")}
          >
            Delete note
          </Button>
          <Button size="sm" variant="ghost" disabled={busy} onClick={() => open("view")}>
            Cancel
          </Button>
        </div>
      )}
      <span role="status" className="text-destructive">
        {error}
      </span>
    </div>
  );
}
