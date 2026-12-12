import { BarList } from "@/components/dashboard/bar-list";
import { Skeleton } from "@/components/ui/skeleton";
import { getDashboardBreakdown } from "@/lib/api";
import { categoryLabels, priorityLabels, sentimentLabels } from "@/lib/labels";

const gridClass = "grid items-start gap-4 lg:grid-cols-2";

export async function Charts() {
  const data = await getDashboardBreakdown();
  // When the backend is down, the dashboard already says so above.
  if (!data) return null;

  return (
    <section aria-label="Charts" className="flex flex-col gap-3">
      <div className={gridClass}>
        <BarList
          title="Requests by category"
          filter="category"
          labels={categoryLabels}
          items={data.by_category.toSorted((a, b) => b.count - a.count)}
        />
        <div className="grid gap-4">
          <BarList
            title="Requests by priority"
            filter="priority"
            labels={priorityLabels}
            // Most urgent first.
            items={data.by_priority.toReversed()}
          />
          <BarList
            title="Customer sentiment"
            filter="sentiment"
            labels={sentimentLabels}
            items={data.by_sentiment}
          />
        </div>
      </div>
      {data.uncategorized > 0 && (
        <p className="text-sm text-muted-foreground">
          {data.uncategorized.toLocaleString("en")} requests aren&apos;t in these charts because
          they haven&apos;t been analyzed yet.
        </p>
      )}
    </section>
  );
}

export function ChartsSkeleton() {
  return (
    <div className={gridClass} aria-hidden>
      <Skeleton className="h-96 rounded-xl" />
      <Skeleton className="h-96 rounded-xl" />
    </div>
  );
}
