import type { Metadata } from "next";
import Link from "next/link";
import { Suspense } from "react";

import { AuditTable } from "@/components/audit/audit-table";
import { buttonVariants } from "@/components/ui/button";
import { Skeleton } from "@/components/ui/skeleton";

export const metadata: Metadata = { title: "Audit log · AI Business Operations Assistant" };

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
      <nav aria-label="Filter entries" className="flex flex-wrap gap-2">
        {tabs.map(({ type, label }) => (
          <Link
            key={label}
            href={type ? `/audit?type=${type}` : "/audit"}
            aria-current={type === current.type ? "page" : undefined}
            className={buttonVariants({ variant: type === current.type ? "secondary" : "ghost" })}
          >
            {label}
          </Link>
        ))}
      </nav>
      <AuditTable filters={filters} />
    </>
  );
}

export default function AuditPage({ searchParams }: PageProps<"/audit">) {
  return (
    <div className="mx-auto flex max-w-6xl flex-col gap-6">
      <header>
        <h1 className="text-2xl font-semibold tracking-tight">Audit log</h1>
        <p className="text-sm text-muted-foreground">
          Changes and decisions people made, and the reports they created.
        </p>
      </header>
      <Suspense fallback={<Skeleton className="h-96 rounded-xl" aria-hidden />}>
        <Entries searchParams={searchParams} />
      </Suspense>
    </div>
  );
}
