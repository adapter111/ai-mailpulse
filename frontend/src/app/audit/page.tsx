import type { Metadata } from "next";
import { Suspense } from "react";

import { PageHeader } from "@/components/layout/page-header";
import { AuditTable } from "@/components/audit/audit-table";
import { TabLinks } from "@/components/tab-links";
import { Skeleton } from "@/components/ui/skeleton";

export const metadata: Metadata = { title: "Log" };

const tabs = [
  { type: null, label: "All" },
  { type: "import", label: "Imports" },
  { type: "request", label: "Requests" },
  { type: "report", label: "Reports" },
  { type: "action", label: "Actions" },
];

async function Entries({ searchParams }: Pick<PageProps<"/audit">, "searchParams">) {
  const params = await searchParams;
  const current = tabs.find(({ type }) => type && type === params.type) ?? tabs[0];
  const page = Number(params.page);
  const filters = new URLSearchParams();
  if (current.type) filters.set("type", current.type);
  if (Number.isInteger(page) && page > 1 && page <= 1_000_000) filters.set("page", String(page));

  return (
    <>
      <div>
        <TabLinks
          label="Filter entries"
          tabs={tabs.map(({ type, label }) => ({
            href: type ? `/audit?type=${type}` : "/audit",
            label,
            current: type === current.type,
          }))}
        />
      </div>
      <AuditTable filters={filters} />
    </>
  );
}

export default function AuditPage({ searchParams }: PageProps<"/audit">) {
  return (
    <>
      <PageHeader
        title="Log"
        description="Changes and decisions people made, and the reports they created."
      />
      <Suspense fallback={<Skeleton className="h-96" aria-hidden />}>
        <Entries searchParams={searchParams} />
      </Suspense>
    </>
  );
}
