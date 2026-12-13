import Link from "next/link";

import { PriorityBadge } from "@/components/requests/badges";
import { buttonVariants } from "@/components/ui/button";
import { getRequests } from "@/lib/api";
import { categoryLabels } from "@/lib/labels";
import type { Priority } from "@/types/api";

const REVIEW_URL = "/requests?view=all&needs_review=true";
const SHOWN = 4;
const URGENCY: (Priority | null)[] = ["critical", "high", "medium", "low", null];

/** Requests that the AI wants a person to check: the most urgent of the latest ones. */
export async function ReviewQueue() {
  const data = await getRequests("view=all&needs_review=true");
  // When the backend is down, the dashboard already says so above.
  if (!data) return null;

  const urgent = data.items.toSorted(
    (a, b) => URGENCY.indexOf(a.priority) - URGENCY.indexOf(b.priority),
  );

  return (
    <section aria-label="Waiting for review" className="panel flex min-w-0 flex-col gap-4 py-7">
      <h2 className="gutter flex min-h-11 items-center text-lg font-medium">
        Waiting for your review
      </h2>
      {data.total === 0 ? (
        <p className="gutter">Nothing to review. The AI was sure about every request.</p>
      ) : (
        <>
          <ul className="flex flex-col px-2 md:px-3">
            {urgent.slice(0, SHOWN).map((item) => (
              <li key={item.id}>
                <Link
                  href={`/requests/${item.id}`}
                  className="flex items-start justify-between gap-6 rounded-2xl px-3 py-3 outline-none transition-colors hover:bg-muted/60 focus-visible:inset-ring-2 focus-visible:inset-ring-ring md:px-4"
                >
                  <span className="min-w-0">
                    <span className="line-clamp-2">{item.summary ?? item.customer_message}</span>
                    {item.category && (
                      <span className="text-sm text-muted-foreground">
                        {categoryLabels[item.category]}
                      </span>
                    )}
                  </span>
                  {item.priority && (
                    <span className="shrink-0 text-sm text-muted-foreground">
                      <PriorityBadge priority={item.priority} />
                    </span>
                  )}
                </Link>
              </li>
            ))}
          </ul>
          <div className="gutter">
            <Link href={REVIEW_URL} className={buttonVariants()}>
              {data.total === 1 ? "Review it" : `Review all ${data.total.toLocaleString("en")}`}
            </Link>
          </div>
        </>
      )}
    </section>
  );
}
