import type { BinKind, BinTarget } from "@/types/api";

/**
 * Deletes or restores a record from the browser. "delete" moves it to the bin, and
 * "delete-for-good" removes it from there. Returns null if it worked, or an error message
 * that can be shown to the user.
 */
export async function sendToBin(
  kind: BinKind,
  id: number,
  action: "delete" | "restore" | "delete-for-good",
): Promise<string | null> {
  const path = `/api/bin/${kind}/${id}${action === "restore" ? "/restore" : ""}`;
  return send(path, { method: action === "delete-for-good" ? "DELETE" : "POST" });
}

/** The same for several records at once. Records that are already gone are left out. */
export const changeMany = (
  action: "delete" | "restore" | "delete_for_good",
  items: BinTarget[],
): Promise<string | null> =>
  send("/api/bin", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ action, items }),
  });

/** The IDs of all records in a list that has several pages, or null if that failed. */
export async function getIds(path: string): Promise<number[] | null> {
  const response = await fetch(`/api${path}`).catch(() => null);
  return response?.ok ? response.json().catch(() => null) : null;
}

async function send(path: string, init: RequestInit): Promise<string | null> {
  const response = await fetch(path, init).catch(() => null);
  if (response?.ok) return null;
  const result = await response?.json().catch(() => null);
  return typeof result?.detail === "string" ? result.detail : "That didn't work. Try again.";
}
