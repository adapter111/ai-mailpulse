import type { Metadata } from "next";
import { Suspense } from "react";

import { ReportForm } from "@/components/reports/report-form";
import { ReportList } from "@/components/reports/report-list";
import { Skeleton } from "@/components/ui/skeleton";
import { getImports } from "@/lib/api";

export const metadata: Metadata = { title: "Reports · AI Business Operations Assistant" };

async function NewReport() {
  const imports = await getImports();
  return imports && imports.length > 0 ? <ReportForm imports={imports} /> : null;
}

export default function ReportsPage() {
  return (
    <div className="mx-auto flex max-w-4xl flex-col gap-6">
      <header>
        <h1 className="text-2xl font-semibold tracking-tight">Reports</h1>
        <p className="text-sm text-muted-foreground">
          Summaries for managers. The figures are calculated; the text is written by AI.
        </p>
      </header>
      <Suspense fallback={<Skeleton className="h-32 rounded-xl" aria-hidden />}>
        <NewReport />
      </Suspense>
      <Suspense fallback={<Skeleton className="h-40 rounded-xl" aria-hidden />}>
        <ReportList />
      </Suspense>
    </div>
  );
}
