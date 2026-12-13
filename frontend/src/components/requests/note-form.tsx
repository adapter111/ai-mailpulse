"use client";

import { useRouter } from "next/navigation";
import { useState } from "react";

import { Button } from "@/components/ui/button";
import { Textarea } from "@/components/ui/textarea";
import { sendChange } from "@/lib/request-client";

export function NoteForm({ id }: { id: number }) {
  const router = useRouter();
  const [content, setContent] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function save(event: React.SubmitEvent) {
    event.preventDefault();
    setBusy(true);
    const failure = await sendChange(id, "POST", "/notes", { content });
    setBusy(false);
    setError(failure);
    if (!failure) {
      setContent("");
      router.refresh();
    }
  }

  return (
    <form onSubmit={save} className="flex flex-col items-start gap-2">
      <Textarea
        aria-label="New note"
        placeholder="Write a note for your team"
        maxLength={5000}
        value={content}
        disabled={busy}
        onChange={(event) => setContent(event.target.value)}
      />
      <div className="flex items-center gap-3">
        <Button type="submit" disabled={busy || !content.trim()}>
          Add note
        </Button>
        <span role="status" className="text-sm text-destructive">
          {error}
        </span>
      </div>
    </form>
  );
}
