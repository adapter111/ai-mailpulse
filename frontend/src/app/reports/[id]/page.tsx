import type { Metadata } from "next";
import Link from "next/link";
import { notFound } from "next/navigation";
import { Suspense } from "react";

import { ReportView } from "@/components/reports/report-view";
import { Skeleton } from "@/components/ui/skeleton";
import { getReport } from "@/lib/api";

export const metadata: Metadata = { title: "Report · AI Business Operations Assistant" };

async function Report({ params }: Pick<PageProps<"/reports/[id]">, "params">) {
  const report = await getReport((await params).id);
  if (report === "missing") notFound();
  if (!report) {
    return (
      <p role="alert" className="text-sm text-muted-foreground">
        This report couldn&apos;t be loaded. Check that the backend is running, then reload this
        page.
      </p>
    );
  }
  return <ReportView report={report} />;
}

export default function ReportPage({ params }: PageProps<"/reports/[id]">) {
  return (
    <div className="mx-auto flex max-w-4xl flex-col gap-6">
      <Link
        href="/reports"
        className="text-sm text-muted-foreground underline-offset-4 hover:underline"
      >
        ← All reports
      </Link>
      <Suspense fallback={<Skeleton className="h-96 rounded-xl" aria-hidden />}>
        <Report params={params} />
      </Suspense>
    </div>
  );
}
