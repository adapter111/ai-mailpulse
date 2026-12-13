import { AnalysisControls } from "@/components/analysis/analysis-controls";
import { Skeleton } from "@/components/ui/skeleton";
import { getAnalysis } from "@/lib/api";

export async function AnalysisPanel() {
  const overview = await getAnalysis();
  // When the backend is down or there are no requests, the top of the page explains what to do.
  if (!overview || overview.completed + overview.pending + overview.failed === 0) return null;
  return <AnalysisControls initial={overview} />;
}

export function AnalysisPanelSkeleton() {
  return <Skeleton className="h-20" aria-hidden />;
}
