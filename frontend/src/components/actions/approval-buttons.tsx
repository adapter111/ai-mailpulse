"use client";

import { Check, X } from "lucide-react";
import { useRouter } from "next/navigation";
import { useState } from "react";

import { ConfirmDialog } from "@/components/bin/confirm-dialog";
import { Button } from "@/components/ui/button";
import { approvalLabels } from "@/lib/labels";
import type { ApprovalStatus } from "@/types/api";

/** Approve or reject an action, and mark it as done once the work is finished. */
export function ApprovalButtons({
  id,
  status,
  title,
}: {
  id: number;
  status: ApprovalStatus;
  title: string;
}) {
  const router = useRouter();
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  /** Returns an error message, or null if it worked. */
  async function save(next: ApprovalStatus): Promise<string | null> {
    setBusy(true);
    const response = await fetch(`/api/actions/${id}`, {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ approval_status: next }),
    }).catch(() => null);
    setBusy(false);
    if (response?.ok) {
      router.refresh();
      return null;
    }
    const result = await response?.json().catch(() => null);
    return typeof result?.detail === "string" ? result.detail : "Couldn't save. Try again.";
  }

  async function decide(next: ApprovalStatus) {
    setError(null);
    setError(await save(next));
  }

  return (
    <div className="flex w-full flex-wrap items-center gap-3">
      <span className="mr-auto" role="status">
        {error ? <span className="text-destructive">{error}</span> : approvalLabels[status]}
      </span>
      {status === "pending" && (
        <>
          <Button variant="outline" disabled={busy} onClick={() => decide("rejected")}>
            <X aria-hidden />
            Reject
          </Button>
          <Button disabled={busy} onClick={() => decide("approved")}>
            <Check aria-hidden />
            Approve
          </Button>
        </>
      )}
      {(status === "approved" || status === "rejected") && (
        <Button variant="ghost" disabled={busy} onClick={() => decide("pending")}>
          Undo
        </Button>
      )}
      {status === "approved" && (
        <ConfirmDialog
          trigger={<Button disabled={busy} />}
          title="Is this action done?"
          description={
            <>
              <strong className="font-medium text-foreground">{title}</strong> moves from Approved
              to Done. Only confirm if the work is really finished.
            </>
          }
          confirmText="Yes, it's done"
          confirmVariant="default"
          onConfirm={() => save("done")}
        >
          <Check aria-hidden />
          Done
        </ConfirmDialog>
      )}
      {status === "done" && (
        <Button variant="ghost" disabled={busy} onClick={() => decide("approved")}>
          Not done
        </Button>
      )}
    </div>
  );
}
