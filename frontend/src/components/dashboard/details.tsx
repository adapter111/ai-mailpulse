import { Breakdown } from "@/components/dashboard/breakdown";
import { Skeleton } from "@/components/ui/skeleton";
import { getDashboardBreakdown, getDashboardSummary } from "@/lib/api";

/** What the requests are about. */
export async function Details() {
  const [breakdown, summary] = await Promise.all([getDashboardBreakdown(), getDashboardSummary()]);
  // Without requests, the top of the page explains how to start.
  if (!breakdown || !summary?.total_requests) return null;

  return <Breakdown data={breakdown} />;
}

export function DetailsSkeleton() {
  return <Skeleton className="h-80" aria-hidden />;
}
