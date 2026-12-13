import { Suspense } from "react";

import { AnalysisPanel, AnalysisPanelSkeleton } from "@/components/analysis/analysis-panel";
import { Charts, ChartsSkeleton } from "@/components/dashboard/charts";
import { SummaryCards, SummaryCardsSkeleton } from "@/components/dashboard/summary-cards";
import { Trends, TrendsSkeleton } from "@/components/dashboard/trends";
import { SystemStatus, SystemStatusSkeleton } from "@/components/dashboard/system-status";

export default function DashboardPage() {
  return (
    <div className="mx-auto flex max-w-6xl flex-col gap-6">
      <header className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <h1 className="text-2xl font-semibold tracking-tight">Dashboard</h1>
          <p className="text-sm text-muted-foreground">
            Overview of imported customer requests.
          </p>
        </div>
        <div className="flex flex-wrap gap-2">
          <Suspense fallback={<SystemStatusSkeleton />}>
            <SystemStatus />
          </Suspense>
        </div>
      </header>
      <Suspense fallback={<SummaryCardsSkeleton />}>
        <SummaryCards />
      </Suspense>
      <Suspense fallback={<AnalysisPanelSkeleton />}>
        <AnalysisPanel />
      </Suspense>
      <Suspense fallback={<TrendsSkeleton />}>
        <Trends />
      </Suspense>
      <Suspense fallback={<ChartsSkeleton />}>
        <Charts />
      </Suspense>
    </div>
  );
}
