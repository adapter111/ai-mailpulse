"use client";

import { Undo2 } from "lucide-react";
import { useRouter } from "next/navigation";
import { useState } from "react";

import { Button } from "@/components/ui/button";
import { sendToBin } from "@/lib/bin-client";
import type { BinKind } from "@/types/api";

export function RestoreButton({ kind, id, name }: { kind: BinKind; id: number; name: string }) {
  const router = useRouter();
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function restore() {
    setBusy(true);
    const failure = await sendToBin(kind, id, "restore");
    setBusy(false);
    setError(failure);
    if (!failure) router.refresh();
  }

  return (
    <div className="flex flex-wrap items-center justify-end gap-2">
      <span role="status" className="text-destructive">
        {error}
      </span>
      <Button
        variant="outline"
        size="sm"
        disabled={busy}
        onClick={restore}
        aria-label={`Restore ${name}`}
      >
        <Undo2 aria-hidden />
        Restore
      </Button>
    </div>
  );
}
