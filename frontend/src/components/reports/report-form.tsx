"use client";

import { CircleAlert } from "lucide-react";
import { useRouter } from "next/navigation";
import { useState } from "react";

import { Alert, AlertDescription } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { NativeSelect, NativeSelectOption } from "@/components/ui/native-select";
import { formatDay } from "@/lib/labels";
import type { ImportRecord } from "@/types/api";

export function ReportForm({ imports }: { imports: ImportRecord[] }) {
  const router = useRouter();
  const [chosen, setChosen] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const importId = chosen ?? String(imports[0].id);

  async function create() {
    setBusy(true);
    setError(null);
    const response = await fetch("/api/reports", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ import_id: Number(importId) }),
    }).catch(() => null);
    const result = await response?.json().catch(() => null);
    setBusy(false);
    if (response?.ok) {
      router.push(`/reports/${result.id}`);
      return;
    }
    setError(
      typeof result?.detail === "string"
        ? result.detail
        : "The report couldn't be created. Check that the backend is running.",
    );
  }

  return (
    <Card>
      <CardHeader>
        <CardTitle>New report</CardTitle>
        <CardDescription>
          Figures and short summaries of requests are sent to Google Gemini.
        </CardDescription>
      </CardHeader>
      <CardContent className="flex flex-col gap-3">
        <div className="flex flex-wrap items-center gap-2">
          <NativeSelect
            aria-label="Import to report on"
            className="max-w-full"
            value={importId}
            disabled={busy}
            onChange={(event) => setChosen(event.target.value)}
          >
            {imports.map((item) => (
              <NativeSelectOption key={item.id} value={item.id}>
                {item.filename} ({item.processed_records} requests, {formatDay(item.created_at)})
              </NativeSelectOption>
            ))}
          </NativeSelect>
          <Button disabled={busy} onClick={create}>
            {busy ? "Writing the report…" : "Create report"}
          </Button>
        </div>
        {error && (
          <Alert variant="destructive">
            <CircleAlert aria-hidden />
            <AlertDescription>{error}</AlertDescription>
          </Alert>
        )}
      </CardContent>
    </Card>
  );
}
