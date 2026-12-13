"use client";

import { useRouter } from "next/navigation";
import { useState, useTransition } from "react";

/** A checkbox on the Learning page that saves right away. */
export function SettingCheckbox({
  path,
  field,
  checked: saved,
  label,
  description,
}: {
  /** Continues the address of the learning endpoint. */
  path: string;
  field: "enabled" | "use_as_example";
  checked: boolean;
  label: string;
  /** A longer name for screen readers, if the label alone is unclear. */
  description?: string;
}) {
  const router = useRouter();
  const [refreshing, startTransition] = useTransition();
  // The new value, until the server's data includes it.
  const [saving, setSaving] = useState<boolean | null>(null);
  const [error, setError] = useState<string | null>(null);

  async function change(next: boolean) {
    setSaving(next);
    setError(null);
    const response = await fetch(`/api/learning${path}`, {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ [field]: next }),
    }).catch(() => null);
    if (!response?.ok) {
      const result = await response?.json().catch(() => null);
      setError(typeof result?.detail === "string" ? result.detail : "Couldn't save. Try again.");
      setSaving(null);
      return;
    }
    startTransition(() => {
      router.refresh();
      setSaving(null);
    });
  }

  const busy = saving !== null || refreshing;
  return (
    <div>
      <label className="flex w-fit cursor-pointer items-center gap-3">
        <input
          type="checkbox"
          className="size-4 accent-brand"
          aria-label={description}
          checked={saving ?? saved}
          disabled={busy}
          onChange={(event) => void change(event.target.checked)}
        />
        {label}
      </label>
      <span role="status" className="text-sm text-destructive">
        {error}
      </span>
    </div>
  );
}
