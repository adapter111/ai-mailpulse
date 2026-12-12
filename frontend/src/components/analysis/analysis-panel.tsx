import { AnalysisControls } from "@/components/analysis/analysis-controls";
import { Skeleton } from "@/components/ui/skeleton";
import { getAnalysis } from "@/lib/api";

export async function AnalysisPanel() {
  const overview = await getAnalysis();
  // When the backend is down, the dashboard already says so above.
  return overview && <AnalysisControls initial={overview} />;
}

export function AnalysisPanelSkeleton() {
  return <Skeleton className="h-36 rounded-xl" aria-hidden />;
}
