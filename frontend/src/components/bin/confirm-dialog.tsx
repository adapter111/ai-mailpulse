"use client";

import { type ReactElement, type ReactNode, useState } from "react";

import {
  AlertDialog,
  AlertDialogClose,
  AlertDialogContent,
  AlertDialogDescription,
  AlertDialogTitle,
  AlertDialogTrigger,
} from "@/components/ui/alert-dialog";
import { Button } from "@/components/ui/button";

/** A button that asks for confirmation before it does something. */
export function ConfirmDialog({
  trigger,
  label,
  children,
  title,
  description,
  confirmText,
  confirmVariant = "destructive",
  onConfirm,
}: {
  trigger: ReactElement;
  /** For screen readers, if the button's text doesn't say enough. */
  label?: string;
  /** What the button shows. */
  children: ReactNode;
  title: string;
  description: ReactNode;
  confirmText: string;
  confirmVariant?: "default" | "destructive";
  /** Returns an error message, or null if it worked. */
  onConfirm: () => Promise<string | null>;
}) {
  const [open, setOpen] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function confirm() {
    setBusy(true);
    const failure = await onConfirm();
    setBusy(false);
    setError(failure);
    if (!failure) setOpen(false);
  }

  return (
    <AlertDialog
      open={open}
      onOpenChange={(next) => {
        setOpen(next);
        setError(null);
      }}
    >
      <AlertDialogTrigger render={trigger} aria-label={label}>
        {children}
      </AlertDialogTrigger>
      <AlertDialogContent>
        <AlertDialogTitle>{title}</AlertDialogTitle>
        <AlertDialogDescription>{description}</AlertDialogDescription>
        {error && (
          <p role="alert" className="text-destructive">
            {error}
          </p>
        )}
        <div className="mt-2 flex justify-end gap-2">
          <AlertDialogClose render={<Button variant="outline" />} disabled={busy}>
            Cancel
          </AlertDialogClose>
          <Button variant={confirmVariant} disabled={busy} onClick={confirm}>
            {confirmText}
          </Button>
        </div>
      </AlertDialogContent>
    </AlertDialog>
  );
}
