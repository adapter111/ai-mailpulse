import type { AnalysisOverview } from "@/types/api";

/** Calls the analysis API from the browser. Throws an Error that can be shown to the user. */
async function call(path: string, init?: RequestInit): Promise<AnalysisOverview> {
  const response = await fetch(`/api/analysis${path}`, init).catch(() => null);
  const result = await response?.json().catch(() => null);
  if (!response?.ok) {
    throw new Error(
      typeof result?.detail === "string"
        ? result.detail
        : "The backend didn't answer. Check that it is running.",
    );
  }
  return result as AnalysisOverview;
}

export const fetchAnalysis = () => call("");

export const startAnalysis = (limit: number | null) =>
  call("", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ limit }),
  });

export const stopAnalysis = () => call("/stop", { method: "POST" });
