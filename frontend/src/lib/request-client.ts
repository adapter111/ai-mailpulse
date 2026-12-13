/**
 * Changes a request from the browser. Returns null if it worked, or an error message that can
 * be shown to the user. `path` continues the address of the request, such as "/notes".
 */
export async function sendChange(
  id: number,
  method: "PATCH" | "POST" | "DELETE",
  path: string,
  body?: object,
): Promise<string | null> {
  const response = await fetch(`/api/requests/${id}${path}`, {
    method,
    headers: { "Content-Type": "application/json" },
    body: body && JSON.stringify(body),
  }).catch(() => null);
  if (response?.ok) return null;
  const result = await response?.json().catch(() => null);
  return typeof result?.detail === "string" ? result.detail : "Couldn't save. Try again.";
}
