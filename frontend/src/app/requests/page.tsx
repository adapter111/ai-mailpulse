import type { Metadata } from "next";
import { Suspense } from "react";

import { RequestFilters } from "@/components/requests/request-filters";
import { RequestTabs } from "@/components/requests/request-tabs";
import { RequestTable } from "@/components/requests/request-table";
import { Skeleton } from "@/components/ui/skeleton";
import { getDashboardBreakdown, getRequests } from "@/lib/api";
import { cleanFilters } from "@/lib/request-filters";

export const metadata: Metadata = { title: "Requests · AI Business Operations Assistant" };

async function Results({ searchParams }: Pick<PageProps<"/requests">, "searchParams">) {
  const filters = cleanFilters(await searchParams);
  const [breakdown, data] = await Promise.all([
    getDashboardBreakdown(),
    getRequests(filters.toString()),
  ]);
  return (
    <>
      <RequestTabs filters={filters} counts={data?.view_counts} />
      <RequestFilters
        key={filters.get("search")}
        current={filters.toString()}
        languages={breakdown?.by_language.map((item) => item.value) ?? []}
      />
      <RequestTable data={data} filters={filters} />
    </>
  );
}

export default function RequestsPage({ searchParams }: PageProps<"/requests">) {
  return (
    <div className="mx-auto flex max-w-6xl flex-col gap-6">
      <header>
        <h1 className="text-2xl font-semibold tracking-tight">Requests</h1>
        <p className="text-sm text-muted-foreground">
          Find customer messages and see what the AI suggests for each one.
        </p>
      </header>
      <Suspense fallback={<Skeleton className="h-96 rounded-xl" aria-hidden />}>
        <Results searchParams={searchParams} />
      </Suspense>
    </div>
  );
}
