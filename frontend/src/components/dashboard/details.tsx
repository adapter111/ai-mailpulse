import { Breakdown } from "@/components/dashboard/breakdown";
import { ReviewQueue } from "@/components/dashboard/review-queue";
import { Skeleton } from "@/components/ui/skeleton";
import { getDashboardBreakdown, getDashboardSummary } from "@/lib/api";

const gridClass = "grid gap-4 lg:grid-cols-2";

/** What needs a person, and what the requests are about. */
export async function Details() {
  const [breakdown, summary] = await Promise.all([getDashboardBreakdown(), getDashboardSummary()]);
  // Without requests, the top of the page explains how to start.
  if (!breakdown || !summary?.total_requests) return null;

  return (
    <div className={gridClass}>
      <ReviewQueue />
      <Breakdown data={breakdown} />
    </div>
  );
}

export function DetailsSkeleton() {
  return (
    <div className={gridClass} aria-hidden>
      <Skeleton className="h-80" />
      <Skeleton className="h-80" />
    </div>
  );
}
