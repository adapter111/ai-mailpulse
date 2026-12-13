import { Suspense } from "react";

import { AnalysisPanel, AnalysisPanelSkeleton } from "@/components/analysis/analysis-panel";
import { Details, DetailsSkeleton } from "@/components/dashboard/details";
import { Overview, OverviewSkeleton } from "@/components/dashboard/overview";

export default function DashboardPage() {
  return (
    <>
      <Suspense fallback={<OverviewSkeleton />}>
        <Overview />
      </Suspense>
      <Suspense fallback={<AnalysisPanelSkeleton />}>
        <AnalysisPanel />
      </Suspense>
      <Suspense fallback={<DetailsSkeleton />}>
        <Details />
      </Suspense>
    </>
  );
}
