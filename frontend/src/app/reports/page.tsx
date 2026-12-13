import type { Metadata } from "next";
import { Suspense } from "react";

import { PageHeader } from "@/components/layout/page-header";
import { ReportForm } from "@/components/reports/report-form";
import { ReportList } from "@/components/reports/report-list";
import { Skeleton } from "@/components/ui/skeleton";
import { getImports } from "@/lib/api";

export const metadata: Metadata = { title: "Reports" };

async function NewReport() {
  const imports = await getImports();
  return imports && imports.length > 0 ? <ReportForm imports={imports} /> : null;
}

export default function ReportsPage() {
  return (
    <>
      <PageHeader
        title="Reports"
        description="Summaries for managers. The figures are calculated; the text is written by AI."
      />
      <Suspense fallback={<Skeleton className="h-32" aria-hidden />}>
        <NewReport />
      </Suspense>
      <Suspense fallback={<Skeleton className="h-40" aria-hidden />}>
        <ReportList />
      </Suspense>
    </>
  );
}
