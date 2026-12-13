import { categoryLabels, priorityLabels, sentimentLabels, statusLabels } from "@/lib/labels";

export const filterOptions = {
  category: { label: "Category", any: "All categories", options: categoryLabels },
  priority: { label: "Priority", any: "All priorities", options: priorityLabels },
  sentiment: { label: "Sentiment", any: "All sentiments", options: sentimentLabels },
  status: { label: "Status", any: "All statuses", options: statusLabels },
} as const;

export const filterKeys = Object.keys(filterOptions) as (keyof typeof filterOptions)[];

type SearchParams = Record<string, string | string[] | undefined>;

/** Keeps only valid filters from the page address, so a mistyped link still works. */
export function cleanFilters(params: SearchParams): URLSearchParams {
  const clean = new URLSearchParams();
  const search = String(params.search ?? "").trim().slice(0, 200);
  if (search) clean.set("search", search);
  for (const key of filterKeys) {
    const value = params[key];
    if (typeof value === "string" && Object.hasOwn(filterOptions[key].options, value)) {
      clean.set(key, value);
    }
  }
  // Any language can occur, so there is no list to check against.
  if (typeof params.language === "string" && /^[a-z]{2,3}$/.test(params.language)) {
    clean.set("language", params.language);
  }
  if (params.needs_review === "true") clean.set("needs_review", "true");
  const page = Number(params.page);
  if (Number.isInteger(page) && page > 1 && page <= 1_000_000) clean.set("page", String(page));
  return clean;
}
