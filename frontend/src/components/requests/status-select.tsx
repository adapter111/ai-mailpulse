"use client";

import { useRouter } from "next/navigation";
import { useId, useState } from "react";

import { NativeSelect, NativeSelectOption } from "@/components/ui/native-select";
import { statusLabels } from "@/lib/labels";
import type { RequestStatus } from "@/types/api";

export function StatusSelect({ id, status }: { id: number; status: RequestStatus }) {
  const router = useRouter();
  const selectId = useId();
  const [value, setValue] = useState(status);
  // This component stays alive while other pages are open, so take over newer server data.
  const [lastStatus, setLastStatus] = useState(status);
  if (status !== lastStatus) {
    setLastStatus(status);
    setValue(status);
  }
  const [state, setState] = useState<"idle" | "saving" | "saved" | "failed">("idle");

  async function change(next: RequestStatus) {
    const previous = value;
    setValue(next);
    setState("saving");
    const response = await fetch(`/api/requests/${id}`, {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ status: next }),
    }).catch(() => null);
    if (response?.ok) {
      setState("saved");
      router.refresh();
    } else {
      setValue(previous);
      setState("failed");
    }
  }

  return (
    <div className="flex items-center gap-2 text-sm">
      <span role="status" className={state === "failed" ? "text-destructive" : "text-muted-foreground"}>
        {state === "saved" && "Saved"}
        {state === "failed" && "Couldn't save. Try again."}
      </span>
      <label htmlFor={selectId}>Status</label>
      <NativeSelect
        id={selectId}
        value={value}
        disabled={state === "saving"}
        onChange={(event) => void change(event.target.value as RequestStatus)}
      >
        {Object.entries(statusLabels).map(([key, label]) => (
          <NativeSelectOption key={key} value={key}>
            {label}
          </NativeSelectOption>
        ))}
      </NativeSelect>
    </div>
  );
}
