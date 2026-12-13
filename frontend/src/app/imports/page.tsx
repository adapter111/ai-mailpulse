import type { Metadata } from "next";
import { Suspense } from "react";

import { PageHeader } from "@/components/layout/page-header";
import { ImportHistory, ImportHistorySkeleton } from "@/components/imports/import-history";
import { ImportWizard } from "@/components/imports/import-wizard";

export const metadata: Metadata = { title: "Imports" };

export default function ImportsPage() {
  return (
    <>
      <PageHeader
        title="Imports"
        description="Add customer requests from a CSV file. You can check everything before it is saved."
      />
      <ImportWizard />
      <Suspense fallback={<ImportHistorySkeleton />}>
        <ImportHistory />
      </Suspense>
    </>
  );
}
