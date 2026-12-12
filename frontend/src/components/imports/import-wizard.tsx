"use client";

import { CircleAlert, CircleCheck, Upload } from "lucide-react";
import { useRouter } from "next/navigation";
import { useRef, useState } from "react";

import { ImportPreviewCard } from "@/components/imports/import-preview-card";
import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert";
import { createImport, previewImport } from "@/lib/import-client";
import { cn } from "@/lib/utils";
import type { ColumnMapping, ImportPreview, ImportRecord } from "@/types/api";

export function ImportWizard() {
  const router = useRouter();
  const [file, setFile] = useState<File | null>(null);
  const [preview, setPreview] = useState<ImportPreview | null>(null);
  const [result, setResult] = useState<ImportRecord | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [dragging, setDragging] = useState(false);
  // Identifies the newest preview, so a slower, older answer can't replace it.
  const latest = useRef(0);

  async function check(target: File, mapping?: ColumnMapping) {
    const id = ++latest.current;
    setError(null);
    setBusy(true);
    try {
      const next = await previewImport(target, mapping);
      if (id === latest.current) setPreview(next);
    } catch (cause) {
      if (id === latest.current) {
        // Nothing is ready to import until a check succeeds.
        setPreview((current) => (mapping && current ? { ...current, mapping, check: null } : null));
        setError((cause as Error).message);
      }
    } finally {
      if (id === latest.current) setBusy(false);
    }
  }

  function chooseFile(next: File | undefined) {
    if (!next) return;
    setFile(next);
    setPreview(null);
    setResult(null);
    void check(next);
  }

  function changeMapping(mapping: ColumnMapping) {
    if (!file || !preview) return;
    // Show the choice right away; the counts follow when the server answers.
    setPreview({ ...preview, mapping, check: null });
    if (mapping.customer_message) {
      void check(file, mapping);
    } else {
      latest.current++;
      setBusy(false);
      setError(null);
    }
  }

  function reset() {
    latest.current++;
    setFile(null);
    setPreview(null);
    setError(null);
    setBusy(false);
  }

  async function runImport() {
    if (!file || !preview) return;
    setError(null);
    setBusy(true);
    try {
      const saved = await createImport(file, preview.mapping);
      reset();
      setResult(saved);
      router.refresh();
    } catch (cause) {
      setError((cause as Error).message);
      setBusy(false);
    }
  }

  return (
    <div className="flex flex-col gap-4">
      {!preview && (
        <label
          onDragOver={(event) => {
            event.preventDefault();
            setDragging(true);
          }}
          onDragLeave={() => setDragging(false)}
          onDrop={(event) => {
            event.preventDefault();
            setDragging(false);
            if (!busy) chooseFile(event.dataTransfer.files[0]);
          }}
          className={cn(
            "flex cursor-pointer flex-col items-center gap-2 rounded-xl border border-dashed px-6 py-12 text-center transition-colors hover:bg-muted/50 has-focus-visible:border-ring has-focus-visible:ring-3 has-focus-visible:ring-ring/50",
            dragging && "border-ring bg-muted",
          )}
        >
          <Upload className="size-6 text-muted-foreground" aria-hidden />
          <span className="font-medium" aria-live="polite">
            {busy ? `Checking ${file?.name}…` : "Choose a CSV file or drop it here"}
          </span>
          <span className="text-sm text-muted-foreground">
            UTF-8, with column names in the first row. Up to 5 MB and 5,000 rows.
          </span>
          <input
            type="file"
            accept=".csv,text/csv"
            className="sr-only"
            disabled={busy}
            onChange={(event) => {
              chooseFile(event.target.files?.[0]);
              // Allows the same file to be chosen again after it was corrected.
              event.target.value = "";
            }}
          />
        </label>
      )}

      {error && (
        <Alert variant="destructive">
          <CircleAlert aria-hidden />
          <AlertTitle>{file ? `Problem with ${file.name}` : "Import problem"}</AlertTitle>
          <AlertDescription>{error}</AlertDescription>
        </Alert>
      )}

      {result && (
        <Alert role="status">
          <CircleCheck aria-hidden />
          <AlertTitle>
            Imported {result.processed_records} of {result.total_records} rows from{" "}
            {result.filename}
          </AlertTitle>
          <AlertDescription>
            {result.duplicate_records} skipped as duplicates, {result.failed_records} rejected.
          </AlertDescription>
        </Alert>
      )}

      {preview && (
        <ImportPreviewCard
          preview={preview}
          busy={busy}
          onMappingChange={changeMapping}
          onImport={runImport}
          onCancel={reset}
        />
      )}
    </div>
  );
}
