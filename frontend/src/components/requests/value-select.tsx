"use client";

import { useRouter } from "next/navigation";
import { useId, useState } from "react";

import { NativeSelect, NativeSelectOption } from "@/components/ui/native-select";
import { categoryLabels, priorityLabels, statusLabels } from "@/lib/labels";
import { sendChange } from "@/lib/request-client";

const fields = {
  status: { label: "Status", options: statusLabels },
  category: { label: "Category", options: categoryLabels },
  priority: { label: "Priority", options: priorityLabels },
};

/** A menu that saves the chosen value right away. */
export function ValueSelect({
  id,
  field,
  value: saved,
}: {
  id: number;
  field: keyof typeof fields;
  value: string | null;
}) {
  const router = useRouter();
  const selectId = useId();
  const { label, options } = fields[field];
  const [value, setValue] = useState(saved);
  // This component stays alive while other pages are open, so take over newer server data.
  const [lastSaved, setLastSaved] = useState(saved);
  if (saved !== lastSaved) {
    setLastSaved(saved);
    setValue(saved);
  }
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState<{ text: string; failed: boolean } | null>(null);

  async function change(next: string) {
    const previous = value;
    setValue(next);
    setBusy(true);
    setMessage(null);
    const error = await sendChange(id, "PATCH", "", { [field]: next });
    setBusy(false);
    setMessage({ text: error ?? "Saved", failed: error !== null });
    if (error) setValue(previous);
    else router.refresh();
  }

  return (
    <div className="flex flex-wrap items-center gap-x-2 gap-y-1 text-sm">
      <label htmlFor={selectId} className="text-muted-foreground">
        {label}
      </label>
      <NativeSelect
        id={selectId}
        value={value ?? ""}
        disabled={busy}
        onChange={(event) => void change(event.target.value)}
      >
        {value === null && (
          <NativeSelectOption value="" disabled>
            Not set
          </NativeSelectOption>
        )}
        {Object.entries(options).map(([key, text]) => (
          <NativeSelectOption key={key} value={key}>
            {text}
          </NativeSelectOption>
        ))}
      </NativeSelect>
      <span
        role="status"
        className={message?.failed ? "text-destructive" : "text-muted-foreground"}
      >
        {message?.text}
      </span>
    </div>
  );
}
