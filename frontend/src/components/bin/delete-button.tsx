"use client";

import { Trash2 } from "lucide-react";
import { useRouter } from "next/navigation";
import { useState } from "react";

import {
  AlertDialog,
  AlertDialogClose,
  AlertDialogContent,
  AlertDialogDescription,
  AlertDialogTitle,
  AlertDialogTrigger,
} from "@/components/ui/alert-dialog";
import { Button } from "@/components/ui/button";
import { sendToBin } from "@/lib/bin-client";
import type { BinKind } from "@/types/api";

const texts: Record<BinKind, { title: string; also?: string }> = {
  import: {
    title: "Delete this import",
    also: "This also removes all of its requests and reports.",
  },
  request: { title: "Delete this request" },
  report: { title: "Delete this report", also: "This also removes its suggested actions." },
  log: { title: "Delete this log entry" },
};

/** Asks for confirmation, then moves a record to the bin, or deletes it for good. */
export function DeleteButton({
  kind,
  id,
  name,
  redirectTo,
  forGood = false,
}: {
  kind: BinKind;
  id: number;
  /** What is deleted, so people can check they chose the right one. */
  name: string;
  /** Where to go afterwards, if the current page is about the deleted record. */
  redirectTo?: "/requests" | "/reports";
  /** For records that are already in the bin. */
  forGood?: boolean;
}) {
  const router = useRouter();
  const [open, setOpen] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const { title, also } = texts[kind];

  async function confirm() {
    setBusy(true);
    const failure = await sendToBin(kind, id, forGood ? "delete-for-good" : "delete");
    setBusy(false);
    setError(failure);
    if (failure) return;
    setOpen(false);
    if (redirectTo) router.push(redirectTo);
    router.refresh();
  }

  return (
    <AlertDialog
      open={open}
      onOpenChange={(next) => {
        setOpen(next);
        setError(null);
      }}
    >
      <AlertDialogTrigger
        render={
          redirectTo ? (
            <Button variant="outline" />
          ) : (
            // Above the link that covers a whole row or card.
            <Button variant="ghost" size="icon-sm" className="relative z-10" />
          )
        }
        aria-label={`Delete ${name}${forGood ? " for good" : ""}`}
      >
        <Trash2 aria-hidden />
        {redirectTo && "Delete"}
      </AlertDialogTrigger>
      <AlertDialogContent>
        <AlertDialogTitle>{forGood ? `${title} for good?` : `${title}?`}</AlertDialogTitle>
        <AlertDialogDescription>
          <strong className="font-medium text-foreground">{name}</strong>
          <br />
          {also}{" "}
          {forGood
            ? "This can't be undone."
            : "You can restore it from the bin for one day. After that, it is deleted for good."}
        </AlertDialogDescription>
        {error && (
          <p role="alert" className="text-destructive">
            {error}
          </p>
        )}
        <div className="mt-2 flex justify-end gap-2">
          <AlertDialogClose render={<Button variant="outline" />} disabled={busy}>
            Cancel
          </AlertDialogClose>
          <Button variant="destructive" disabled={busy} onClick={confirm}>
            {forGood ? "Yes, delete for good" : "Yes, delete"}
          </Button>
        </div>
      </AlertDialogContent>
    </AlertDialog>
  );
}
