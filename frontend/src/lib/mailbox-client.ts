import type { MailCheckResult, Mailbox, MailboxUpdate } from "@/types/api";

/** Backend calls made in the browser. They throw an Error whose message can be shown. */
async function send<T>(
  path: string,
  method: "PATCH" | "POST",
  body?: object,
): Promise<T> {
  const response = await fetch(`/api/mailbox${path}`, {
    method,
    headers: body ? { "Content-Type": "application/json" } : undefined,
    body: body && JSON.stringify(body),
  }).catch(() => null);
  const result = await response?.json().catch(() => null);
  if (response?.ok) return result as T;
  const detail = result?.detail;
  if (typeof detail === "string") throw new Error(detail);
  // A field that didn't pass the checks.
  if (Array.isArray(detail) && typeof detail[0]?.msg === "string") {
    throw new Error(detail[0].msg.replace(/^Value error, /, ""));
  }
  throw new Error("The backend couldn't be reached. Check that it is running.");
}

export const saveMailbox = (update: MailboxUpdate) =>
  send<Mailbox>("", "PATCH", update);

export const checkMailbox = () => send<MailCheckResult>("/check", "POST");
