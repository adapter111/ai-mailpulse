import Link from "next/link";

import { PageHeader } from "@/components/layout/page-header";
import { WeeklyChart } from "@/components/dashboard/weekly-chart";
import { buttonVariants } from "@/components/ui/button";
import { Skeleton } from "@/components/ui/skeleton";
import { getDashboardSummary, getHealth, getTrends } from "@/lib/api";
import { findMainTrend, weeksText, writeHeadline } from "@/lib/headline";
import { trendLabel } from "@/lib/labels";
import type { Category, DashboardSummary, Trend, TrendOverview } from "@/types/api";

const figures = [
  { key: "total_requests", label: "requests", href: "/requests?view=all" },
  { key: "open_requests", label: "still open", href: "/requests" },
  {
    key: "needs_review",
    label: "need a person",
    href: "/requests?view=all&needs_review=true",
  },
] as const;

/** The main finding, the weekly chart and the most important figures. */
export async function Overview() {
  const [summary, trends] = await Promise.all([getDashboardSummary(), getTrends()]);

  if (!summary) {
    const health = await getHealth();
    return (
      <div role="alert">
        <PageHeader
          title={health ? "The database can't be reached" : "The backend can't be reached"}
          description={
            health
              ? "Start PostgreSQL, then reload this page."
              : "Start the backend, then reload this page."
          }
        />
      </div>
    );
  }

  if (summary.total_requests === 0) {
    return (
      <PageHeader
        title="Nothing here yet"
        description="Import a CSV file with customer messages to get started."
      >
        <Link href="/imports" className={buttonVariants()}>
          Import a file
        </Link>
      </PageHeader>
    );
  }

  const main = trends ? findMainTrend(trends.trends) : undefined;
  const hasChart = trends !== null && trends.weeks.length > 0;
  return (
    <>
      <header className="flex flex-col gap-4 pt-10 pb-6 md:pt-16 md:pb-10">
        <h1 className="max-w-4xl font-heading text-4xl leading-[1.08] tracking-tight text-balance md:text-6xl">
          {main && trends ? writeHeadline(main, trends) : quietHeadline(summary, trends)}
        </h1>
        {main && trends && (
          <p className="text-lg text-muted-foreground">
            From {main.previous} to {main.recent}, comparing the last{" "}
            {weeksText(trends.period_weeks)} with the{" "}
            {trends.period_weeks === 1 ? "one" : weeksText(trends.period_weeks).split(" ")[0]}{" "}
            before
          </p>
        )}
      </header>
      <div className="panel flex flex-col lg:flex-row">
        {hasChart && (
          <section aria-label="Trends" className="gutter flex min-w-0 flex-1 flex-col gap-6 py-7">
            <WeeklyChart
              // Starts again when another category becomes the main one.
              key={main?.value}
              weeks={trends.weeks}
              highlight={main?.kind === "category" ? (main.value as Category) : "all"}
            />
            <OtherChanges trends={trends} main={main} />
          </section>
        )}
        <Figures
          summary={summary}
          className={hasChart ? "max-lg:border-t lg:w-64 lg:shrink-0 lg:border-l" : "w-full"}
        />
      </div>
    </>
  );
}

const quietHeadline = (summary: DashboardSummary, trends: TrendOverview | null) =>
  trends?.period_weeks
    ? `No big changes in the last ${weeksText(trends.period_weeks)}`
    : `${summary.open_requests.toLocaleString("en")} of ${summary.total_requests.toLocaleString("en")} requests are open`;

function OtherChanges({ trends, main }: { trends: TrendOverview; main: Trend | undefined }) {
  const others = trends.trends.filter((trend) => trend !== main);
  return (
    <>
      {others.length > 0 && (
        <dl className="flex flex-wrap items-baseline gap-x-8 gap-y-2">
          {others.map((trend) => (
            <div key={`${trend.kind}-${trend.value}`} className="flex items-baseline gap-2">
              <dt className="text-muted-foreground">{trendLabel(trend)}</dt>
              <dd title={`${trend.previous} → ${trend.recent}`}>
                {trend.change_percent === null
                  ? "new"
                  : `${trend.change_percent > 0 ? "+" : "−"}${Math.abs(trend.change_percent)}%`}
              </dd>
            </div>
          ))}
        </dl>
      )}
      {!trends.analysis_complete && (
        <p>Analyze the remaining requests to compare categories, priorities and sentiment.</p>
      )}
    </>
  );
}

function Figures({ summary, className }: { summary: DashboardSummary; className: string }) {
  return (
    <div className={`flex gap-1 p-3 lg:flex-col ${className}`}>
      {figures.map(({ key, label, href }) => (
        <Link
          key={key}
          href={href}
          className="flex flex-1 flex-col rounded-2xl lg:justify-center px-3 py-4 text-muted-foreground outline-none transition-colors hover:bg-muted/60 focus-visible:inset-ring-2 focus-visible:inset-ring-ring md:px-5"
        >
          <span className="font-heading text-4xl tracking-tight text-foreground md:text-5xl">
            {summary[key].toLocaleString("en")}
          </span>
          {label}
        </Link>
      ))}
    </div>
  );
}

export function OverviewSkeleton() {
  return (
    <div className="flex flex-col gap-10 pt-16" aria-hidden>
      <Skeleton className="h-28 max-w-2xl" />
      <Skeleton className="h-80" />
    </div>
  );
}
