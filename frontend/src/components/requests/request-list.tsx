import Link from "next/link";

import { SelectBox, Selection } from "@/components/bin/selection";
import { PageLinks } from "@/components/page-links";
import {
  categoryLabels,
  formatSentDay,
  languageLabel,
  priorityLabels,
  statusLabels,
} from "@/lib/labels";
import { cn } from "@/lib/utils";
import type { RequestListItem, RequestPage, RequestView } from "@/types/api";

const emptyTexts: Record<RequestView, string> = {
  new: "No new requests.",
  in_progress: "Nothing in progress. Set a request's status to In progress to see it here.",
  resolved: "Nothing here yet. Requests move here when their status is Resolved or Closed.",
  all: "",
};

function describe(item: RequestListItem): string {
  const parts = [
    item.category && categoryLabels[item.category],
    item.priority && `${priorityLabels[item.priority].toLowerCase()} priority`,
    // New is the normal case, so only other statuses are worth a mention.
    item.status !== "new" && statusLabels[item.status].toLowerCase(),
    item.language && item.language !== "en" && languageLabel(item.language),
    item.needs_review && "needs review",
  ];
  return parts.filter(Boolean).join(", ") || "Not analyzed yet";
}

/** One page of requests. On wide screens, a click opens the request beside the list. */
export function RequestList({
  data,
  filters,
  openId,
}: {
  data: RequestPage;
  filters: URLSearchParams;
  /** The request that is shown beside the list. */
  openId: number | undefined;
}) {
  if (data.total === 0) {
    const isFiltered = [...filters.keys()].some((key) => key !== "page" && key !== "view");
    return (
      <p className="gutter pt-4 pb-10">
        {isFiltered ? (
          "No requests match these filters."
        ) : data.view_counts.all > 0 ? (
          emptyTexts[filters.get("view") as RequestView]
        ) : (
          <>
            No requests yet.{" "}
            <Link href="/imports" className="underline underline-offset-4">
              Import a CSV file
            </Link>{" "}
            to get started.
          </>
        )}
      </p>
    );
  }

  const query = new URLSearchParams(filters);
  query.delete("page");

  return (
    <Selection
      items={data.items.map(({ id }) => ({ kind: "request", id }))}
      nouns={["request", "requests"]}
      everything={{ total: data.total, kind: "request", path: `/requests/ids?${query}` }}
    >
      <ul className="flex flex-col gap-0.5 px-2 md:px-3">
        {data.items.map((item) => {
          const beside = new URLSearchParams(filters);
          beside.set("request", String(item.id));
          const text = item.summary ?? item.customer_message;
          const linkClass =
            "line-clamp-2 outline-none after:absolute after:inset-0 after:rounded-2xl focus-visible:after:inset-ring-2 focus-visible:after:inset-ring-ring";
          return (
            <li
              key={item.id}
              className={cn(
                "relative flex gap-3 rounded-2xl px-3 py-3.5 transition-colors hover:bg-muted/60 has-checked:bg-muted md:px-4 [&>label]:-mt-1",
                item.id === openId &&
                  "lg:bg-background lg:shadow-xs lg:hover:bg-background lg:has-checked:bg-background",
              )}
            >
              <SelectBox kind="request" id={item.id} name={item.external_id ?? text} />
              <div className="min-w-0 flex-1">
                {/* The link covers the whole row. Small screens have no room beside the list. */}
                <Link
                  href={`/requests?${beside}`}
                  scroll={false}
                  aria-current={item.id === openId ? "true" : undefined}
                  className={cn(linkClass, "max-lg:hidden")}
                >
                  {text}
                </Link>
                <Link href={`/requests/${item.id}`} className={cn(linkClass, "lg:hidden")}>
                  {text}
                </Link>
                <span className="mt-0.5 block text-sm text-muted-foreground">{describe(item)}</span>
              </div>
              <span className="shrink-0 text-sm leading-6 text-muted-foreground">
                {formatSentDay(item.submitted_at)}
              </span>
            </li>
          );
        })}
      </ul>
      <div className="gutter flex min-h-11 flex-wrap items-center justify-between gap-3 py-5">
        <span>
          {data.total.toLocaleString("en")} {data.total === 1 ? "request" : "requests"}, page{" "}
          {data.page} of {data.pages}
        </span>
        <PageLinks path="/requests" filters={filters} page={data.page} pages={data.pages} />
      </div>
    </Selection>
  );
}
