import type { Metadata } from "next";
import { notFound } from "next/navigation";
import { Suspense } from "react";

import { BackLink } from "@/components/layout/back-link";
import { ReportView } from "@/components/reports/report-view";
import { Skeleton } from "@/components/ui/skeleton";
import { getReport } from "@/lib/api";

export const metadata: Metadata = { title: "Report" };

async function Report({ params }: Pick<PageProps<"/reports/[id]">, "params">) {
  const report = await getReport((await params).id);
  if (report === "missing") notFound();
  if (!report) {
    return (
      <p role="alert" className="panel gutter py-10">
        This report couldn&apos;t be loaded. Check that the backend is running, then reload this
        page.
      </p>
    );
  }
  return <ReportView report={report} />;
}

export default function ReportPage({ params }: PageProps<"/reports/[id]">) {
  return (
    <>
      <BackLink href="/reports">All reports</BackLink>
      <Suspense fallback={<Skeleton className="h-96" aria-hidden />}>
        <Report params={params} />
      </Suspense>
    </>
  );
}
