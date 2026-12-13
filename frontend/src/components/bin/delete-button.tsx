"use client";

import { Trash2 } from "lucide-react";
import { useRouter } from "next/navigation";

import { ConfirmDialog } from "@/components/bin/confirm-dialog";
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
  const { title, also } = texts[kind];

  async function remove() {
    const failure = await sendToBin(kind, id, forGood ? "delete-for-good" : "delete");
    if (failure) return failure;
    if (redirectTo) router.push(redirectTo);
    router.refresh();
    return null;
  }

  return (
    <ConfirmDialog
      trigger={
        redirectTo ? (
          <Button variant="outline" />
        ) : (
          // Above the link that covers a whole row or card.
          <Button variant="ghost" size="icon-sm" className="relative z-10" />
        )
      }
      label={`Delete ${name}${forGood ? " for good" : ""}`}
      title={forGood ? `${title} for good?` : `${title}?`}
      description={
        <>
          <strong className="font-medium text-foreground">{name}</strong>
          <br />
          {also}{" "}
          {forGood
            ? "This can't be undone."
            : "You can restore it from the bin for one day. After that, it is deleted for good."}
        </>
      }
      confirmText={forGood ? "Yes, delete for good" : "Yes, delete"}
      onConfirm={remove}
    >
      <Trash2 aria-hidden />
      {redirectTo && "Delete"}
    </ConfirmDialog>
  );
}
