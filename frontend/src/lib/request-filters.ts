import { categoryLabels, priorityLabels, sentimentLabels, statusLabels } from "@/lib/labels";
import type { RequestStatus, RequestView } from "@/types/api";

/** The tabs on the Requests page, and which statuses each one shows. */
export const views: Record<RequestView, { label: string; statuses: RequestStatus[] }> = {
  new: { label: "New", statuses: ["new"] },
  in_progress: { label: "In progress", statuses: ["in_progress"] },
  resolved: { label: "Resolved", statuses: ["resolved", "closed"] },
  all: { label: "All", statuses: ["new", "in_progress", "resolved", "closed"] },
};

export const filterOptions = {
  category: { label: "Category", any: "All categories", options: categoryLabels },
  priority: { label: "Priority", any: "All priorities", options: priorityLabels },
  sentiment: { label: "Sentiment", any: "All sentiments", options: sentimentLabels },
  status: { label: "Status", any: "All statuses", options: statusLabels },
} as const;

export const filterKeys = Object.keys(filterOptions) as (keyof typeof filterOptions)[];

type SearchParams = Record<string, string | string[] | undefined>;

/**
 * Keeps only valid filters from the page address, so a mistyped link still works. The result
 * always has a tab, which is the new requests unless the address says otherwise.
 */
export function cleanFilters(params: SearchParams): URLSearchParams {
  const clean = new URLSearchParams();
  const view = Object.hasOwn(views, String(params.view)) ? (params.view as RequestView) : "new";
  clean.set("view", view);
  const search = String(params.search ?? "").trim().slice(0, 200);
  if (search) clean.set("search", search);
  for (const key of filterKeys) {
    const value = params[key];
    if (typeof value === "string" && Object.hasOwn(filterOptions[key].options, value)) {
      clean.set(key, value);
    }
  }
  // A status from another tab would never match anything.
  if (!views[view].statuses.includes(clean.get("status") as RequestStatus)) clean.delete("status");
  // Any language can occur, so there is no list to check against.
  if (typeof params.language === "string" && /^[a-z]{2,3}$/.test(params.language)) {
    clean.set("language", params.language);
  }
  if (params.needs_review === "true") clean.set("needs_review", "true");
  const page = Number(params.page);
  if (Number.isInteger(page) && page > 1 && page <= 1_000_000) clean.set("page", String(page));
  return clean;
}
