import { TrendList } from "@/components/dashboard/trend-list";
import { WeeklyChart } from "@/components/dashboard/weekly-chart";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";
import { getTrends } from "@/lib/api";

const gridClass = "grid items-start gap-4 lg:grid-cols-3";

export async function Trends() {
  const data = await getTrends();
  // Without dated requests there is nothing to show over time.
  if (!data || data.weeks.length === 0) return null;

  return (
    <section aria-label="Trends" className={gridClass}>
      <WeeklyChart weeks={data.weeks} />
      <Card>
        <CardHeader>
          <CardTitle>What is changing</CardTitle>
          {data.period_weeks > 0 && (
            <CardDescription>
              Last {data.period_weeks === 1 ? "week" : `${data.period_weeks} weeks`} compared with
              the {data.period_weeks === 1 ? "week" : `${data.period_weeks} weeks`} before
            </CardDescription>
          )}
        </CardHeader>
        <CardContent className="flex flex-col gap-3">
          {data.period_weeks === 0 ? (
            <p className="text-sm text-muted-foreground">
              At least two weeks of requests are needed to compare periods.
            </p>
          ) : (
            <>
              {data.trends.length > 0 ? (
                <TrendList trends={data.trends} />
              ) : (
                <p className="text-sm text-muted-foreground">No clear changes found.</p>
              )}
              {!data.analysis_complete && (
                <p className="text-sm text-muted-foreground">
                  Analyze the remaining requests to compare categories, priorities and sentiment.
                </p>
              )}
            </>
          )}
        </CardContent>
      </Card>
    </section>
  );
}

export function TrendsSkeleton() {
  return (
    <div className={gridClass} aria-hidden>
      <Skeleton className="h-80 rounded-xl lg:col-span-2" />
      <Skeleton className="h-80 rounded-xl" />
    </div>
  );
}
