import type { Metadata } from "next";
import { Suspense } from "react";

import { ImportHistory, ImportHistorySkeleton } from "@/components/imports/import-history";
import { ImportWizard } from "@/components/imports/import-wizard";

export const metadata: Metadata = { title: "Imports · AI Business Operations Assistant" };

export default function ImportsPage() {
  return (
    <div className="mx-auto flex max-w-6xl flex-col gap-6">
      <header>
        <h1 className="text-2xl font-semibold tracking-tight">Imports</h1>
        <p className="text-sm text-muted-foreground">
          Add customer requests from a CSV file. You can check everything before it is saved.
        </p>
      </header>
      <ImportWizard />
      <Suspense fallback={<ImportHistorySkeleton />}>
        <ImportHistory />
      </Suspense>
    </div>
  );
}
