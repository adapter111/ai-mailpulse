import type { ColumnMapping, ImportPreview, ImportRecord } from "@/types/api";

/** Sends a CSV file from the browser. Throws an Error whose message can be shown to the user. */
async function send<T>(path: string, file: File, mapping?: ColumnMapping): Promise<T> {
  const body = new FormData();
  body.set("file", file);
  for (const [field, column] of Object.entries(mapping ?? {})) {
    if (column) body.set(field, column);
  }

  let response: Response;
  try {
    response = await fetch(`/api/imports${path}`, { method: "POST", body });
  } catch {
    // Also happens when the file was changed or deleted after it was chosen.
    throw new Error("The file couldn't be sent. Choose it again and retry.");
  }
  const result = await response.json().catch(() => null);
  if (!response.ok) {
    throw new Error(
      typeof result?.detail === "string"
        ? result.detail
        : "The server couldn't process the file. Check that the backend is running.",
    );
  }
  return result as T;
}

export const previewImport = (file: File, mapping?: ColumnMapping) =>
  send<ImportPreview>("/preview", file, mapping);

export const createImport = (file: File, mapping: ColumnMapping) =>
  send<ImportRecord>("", file, mapping);
