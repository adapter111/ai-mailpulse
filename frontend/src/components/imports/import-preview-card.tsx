import { Button } from "@/components/ui/button";
import {
  Card,
  CardContent,
  CardDescription,
  CardFooter,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { NativeSelect, NativeSelectOption } from "@/components/ui/native-select";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import type { ColumnMapping, ImportPreview } from "@/types/api";

const fields = [
  { key: "customer_message", label: "Customer message", hint: "Required" },
  { key: "external_id", label: "Request ID", hint: "Optional. Helps find duplicates" },
  { key: "submitted_at", label: "Date sent", hint: "Optional. Needed for trends" },
] as const;

const counts = [
  { key: "ready", label: "Ready to import" },
  { key: "duplicates", label: "Duplicates to skip" },
  { key: "failed", label: "Rows to reject" },
  { key: "unreadable_dates", label: "Unreadable dates" },
] as const;

type Props = {
  preview: ImportPreview;
  busy: boolean;
  onMappingChange: (mapping: ColumnMapping) => void;
  onImport: () => void;
  onCancel: () => void;
};

export function ImportPreviewCard({ preview, busy, onMappingChange, onImport, onCancel }: Props) {
  const { check, mapping } = preview;
  const problems = check ? check.duplicates + check.failed + check.unreadable_dates : 0;

  return (
    <Card>
      <CardHeader>
        <CardTitle className="break-all">{preview.filename}</CardTitle>
        <CardDescription>
          {preview.total_rows} rows, {preview.columns.length} columns. Nothing is saved yet.
        </CardDescription>
      </CardHeader>

      <CardContent className="flex flex-col gap-6">
        <section aria-labelledby="mapping-title">
          <h2 id="mapping-title" className="mb-3 font-medium">
            Match the columns
          </h2>
          <div className="grid gap-4 sm:grid-cols-3">
            {fields.map(({ key, label, hint }) => (
              <div key={key} className="flex flex-col gap-1">
                <label htmlFor={key} className="text-sm">
                  {label}
                </label>
                <NativeSelect
                  id={key}
                  className="w-full"
                  aria-describedby={`${key}-hint`}
                  value={mapping[key] ?? ""}
                  onChange={(event) =>
                    onMappingChange({ ...mapping, [key]: event.target.value || null })
                  }
                >
                  <NativeSelectOption value="">
                    {key === "customer_message" ? "Choose a column" : "Not in this file"}
                  </NativeSelectOption>
                  {preview.columns.map((column) => (
                    <NativeSelectOption key={column} value={column}>
                      {column}
                    </NativeSelectOption>
                  ))}
                </NativeSelect>
                <span id={`${key}-hint`} className="text-xs text-muted-foreground">
                  {hint}
                </span>
              </div>
            ))}
          </div>
        </section>

        <section aria-labelledby="check-title" aria-live="polite">
          <h2 id="check-title" className="mb-3 font-medium">
            Check the result
          </h2>
          <dl className="grid grid-cols-2 gap-3 sm:grid-cols-4">
            {counts.map(({ key, label }) => (
              <div key={key} className="flex flex-col-reverse rounded-lg border px-3 py-2">
                <dt className="text-xs text-muted-foreground">{label}</dt>
                <dd className="text-xl font-semibold tabular-nums">{check ? check[key] : "–"}</dd>
              </div>
            ))}
          </dl>
          {check && check.issues.length > 0 && (
            <details className="mt-3 text-sm">
              <summary className="cursor-pointer">Show problems</summary>
              <ul className="mt-2 flex flex-col gap-1 text-muted-foreground">
                {check.issues.map((issue, index) => (
                  <li key={index}>
                    <span className="tabular-nums">Line {issue.line}:</span> {issue.reason}
                  </li>
                ))}
                {problems > check.issues.length && (
                  <li>And {problems - check.issues.length} more.</li>
                )}
              </ul>
            </details>
          )}
        </section>

        <section aria-labelledby="sample-title">
          <h2 id="sample-title" className="mb-3 font-medium">
            First rows
          </h2>
          <Table>
            <TableHeader>
              <TableRow>
                {preview.columns.map((column) => (
                  <TableHead key={column} className="h-auto py-2 align-top">
                    {column}
                    {preview.missing_values[column] > 0 && (
                      <span className="block text-xs font-normal text-muted-foreground">
                        {preview.missing_values[column]} empty
                      </span>
                    )}
                  </TableHead>
                ))}
              </TableRow>
            </TableHeader>
            <TableBody>
              {preview.sample_rows.map((row, rowIndex) => (
                <TableRow key={rowIndex}>
                  {row.map((value, index) => (
                    <TableCell key={index} className="max-w-md truncate" title={value}>
                      {value}
                    </TableCell>
                  ))}
                </TableRow>
              ))}
            </TableBody>
          </Table>
        </section>
      </CardContent>

      <CardFooter className="justify-end gap-2">
        <Button variant="outline" onClick={onCancel} disabled={busy}>
          Cancel
        </Button>
        <Button onClick={onImport} disabled={busy || !check?.ready}>
          {busy ? "Working…" : check ? `Import ${check.ready} requests` : "Import"}
        </Button>
      </CardFooter>
    </Card>
  );
}
