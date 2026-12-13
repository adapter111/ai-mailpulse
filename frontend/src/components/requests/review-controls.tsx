"use client";

import { Check, RefreshCw, X } from "lucide-react";
import { useRouter } from "next/navigation";
import { useState } from "react";

import { Button } from "@/components/ui/button";
import { reviewLabels } from "@/lib/labels";
import { sendChange } from "@/lib/request-client";
import type { Analysis } from "@/types/api";

/** Accept or reject the AI's result, or ask the AI again. */
export function ReviewControls({ id, analysis }: { id: number; analysis: Analysis | null }) {
  const router = useRouter();
  const [busy, setBusy] = useState<"review" | "analysis" | null>(null);
  const [error, setError] = useState<string | null>(null);

  async function send(kind: "review" | "analysis", body?: object) {
    setBusy(kind);
    setError(null);
    const failure = await sendChange(id, "POST", `/${kind}`, body);
    setBusy(null);
    setError(failure);
    if (!failure) router.refresh();
  }

  const decide = (decision: "accepted" | "rejected" | "pending") =>
    send("review", { analysis_id: analysis?.id, decision });

  return (
    <div className="flex w-full flex-wrap items-center gap-2 text-sm">
      <span className="mr-auto" role="status">
        {error ? (
          <span className="text-destructive">{error}</span>
        ) : (
          analysis && reviewLabels[analysis.review_status]
        )}
      </span>
      <Button variant="ghost" disabled={busy !== null} onClick={() => send("analysis")}>
        <RefreshCw aria-hidden />
        {busy === "analysis" ? "Analyzing…" : analysis ? "Analyze again" : "Analyze now"}
      </Button>
      {analysis?.review_status === "pending" && (
        <>
          <Button variant="outline" disabled={busy !== null} onClick={() => decide("rejected")}>
            <X aria-hidden />
            Reject
          </Button>
          <Button disabled={busy !== null} onClick={() => decide("accepted")}>
            <Check aria-hidden />
            Accept
          </Button>
        </>
      )}
      {analysis && analysis.review_status !== "pending" && (
        <Button variant="ghost" disabled={busy !== null} onClick={() => decide("pending")}>
          Review again
        </Button>
      )}
    </div>
  );
}
