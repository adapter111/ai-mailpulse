import type { Metadata } from "next";
import { Suspense } from "react";

import { PageHeader } from "@/components/layout/page-header";
import { BinTable } from "@/components/bin/bin-table";
import { Skeleton } from "@/components/ui/skeleton";

export const metadata: Metadata = { title: "Bin" };

export default function BinPage() {
  return (
    <>
      <PageHeader
        title="Bin"
        description="Deleted items stay here for one day, unless you delete them for good sooner. Restoring an import also brings back its requests and reports."
      />
      <Suspense fallback={<Skeleton className="h-40" aria-hidden />}>
        <BinTable />
      </Suspense>
    </>
  );
}
