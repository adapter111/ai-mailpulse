import Link from "next/link";

import { buttonVariants } from "@/components/ui/button";
import { views } from "@/lib/request-filters";
import type { RequestPage, RequestView } from "@/types/api";

/** Switches between open and resolved requests. Other filters stay, except for the status. */
export function RequestTabs({
  filters,
  counts,
}: {
  filters: URLSearchParams;
  counts: RequestPage["view_counts"] | undefined;
}) {
  return (
    <nav aria-label="Open or resolved requests" className="flex flex-wrap gap-2">
      {(Object.keys(views) as RequestView[]).map((view) => {
        const current = filters.get("view") === view;
        const query = new URLSearchParams(filters);
        query.set("view", view);
        query.delete("status");
        query.delete("page");
        return (
          <Link
            key={view}
            href={`/requests?${query}`}
            aria-current={current ? "page" : undefined}
            className={buttonVariants({ variant: current ? "secondary" : "ghost" })}
          >
            {views[view].label}
            {counts && (
              <span className="text-muted-foreground tabular-nums">
                {counts[view].toLocaleString("en")}
              </span>
            )}
          </Link>
        );
      })}
    </nav>
  );
}
