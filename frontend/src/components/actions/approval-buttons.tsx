"use client";

import { Check, X } from "lucide-react";
import { useRouter } from "next/navigation";
import { useState } from "react";

import { Button } from "@/components/ui/button";
import { approvalLabels } from "@/lib/labels";
import type { ApprovalStatus } from "@/types/api";

export function ApprovalButtons({ id, status }: { id: number; status: ApprovalStatus }) {
  const router = useRouter();
  const [busy, setBusy] = useState(false);
  const [failed, setFailed] = useState(false);

  async function decide(next: ApprovalStatus) {
    setBusy(true);
    const response = await fetch(`/api/actions/${id}`, {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ approval_status: next }),
    }).catch(() => null);
    setFailed(!response?.ok);
    setBusy(false);
    if (response?.ok) router.refresh();
  }

  return (
    <div className="flex w-full flex-wrap items-center gap-2 text-sm">
      <span className="mr-auto" role="status">
        {failed ? (
          <span className="text-destructive">Couldn&apos;t save. Try again.</span>
        ) : (
          approvalLabels[status]
        )}
      </span>
      {status === "pending" ? (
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
      ) : (
        <Button variant="ghost" disabled={busy} onClick={() => decide("pending")}>
          Undo
        </Button>
      )}
    </div>
  );
}
