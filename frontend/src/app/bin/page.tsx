import type { Metadata } from "next";
import { Suspense } from "react";

import { BinTable } from "@/components/bin/bin-table";
import { Skeleton } from "@/components/ui/skeleton";

export const metadata: Metadata = { title: "Bin · AI Business Operations Assistant" };

export default function BinPage() {
  return (
    <div className="mx-auto flex max-w-6xl flex-col gap-6">
      <header>
        <h1 className="text-2xl font-semibold tracking-tight">Bin</h1>
        <p className="text-sm text-muted-foreground">
          Deleted items stay here for one day, unless you delete them for good sooner. Restoring an
          import also brings back its requests and reports.
        </p>
      </header>
      <Suspense fallback={<Skeleton className="h-40 rounded-xl" aria-hidden />}>
        <BinTable />
      </Suspense>
    </div>
  );
}
