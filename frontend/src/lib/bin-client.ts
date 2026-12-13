import type { BinKind } from "@/types/api";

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
  const response = await fetch(path, {
    method: action === "delete-for-good" ? "DELETE" : "POST",
  }).catch(() => null);
  if (response?.ok) return null;
  const result = await response?.json().catch(() => null);
  return typeof result?.detail === "string" ? result.detail : "That didn't work. Try again.";
}
