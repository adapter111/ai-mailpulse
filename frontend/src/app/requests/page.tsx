import type { Metadata } from "next";
import { Suspense } from "react";

import { PageHeader } from "@/components/layout/page-header";
import { RequestDetails } from "@/components/requests/request-details";
import { RequestFilters } from "@/components/requests/request-filters";
import { RequestList } from "@/components/requests/request-list";
import { TabLinks } from "@/components/tab-links";
import { Skeleton } from "@/components/ui/skeleton";
import { getDashboardBreakdown, getRequest, getRequests } from "@/lib/api";
import { cleanFilters, views } from "@/lib/request-filters";
import type { RequestView } from "@/types/api";

export const metadata: Metadata = { title: "Requests" };

const titles: Record<RequestView, (count: string, noun: string) => string> = {
  new: (count, noun) => `${count} new ${noun}`,
  in_progress: (count, noun) => `${count} ${noun} in progress`,
  resolved: (count, noun) => `${count} resolved ${noun}`,
  all: (count, noun) => `${count} ${noun}`,
};

async function Results({ searchParams }: Pick<PageProps<"/requests">, "searchParams">) {
  const params = await searchParams;
  const filters = cleanFilters(params);
  const [breakdown, data] = await Promise.all([
    getDashboardBreakdown(),
    getRequests(filters.toString()),
  ]);

  if (!data) {
    return (
      <div role="alert">
        <PageHeader
          title="Requests"
          description="The requests couldn't be loaded. Check that the backend is running, then reload this page."
        />
      </div>
    );
  }

  const view = filters.get("view") as RequestView;
  const chosen = Number(params.request);
  // Without a choice, the first request is open, so the space beside the list is never empty.
  const openId = Number.isInteger(chosen) && chosen > 0 ? chosen : data.items[0]?.id;

  return (
    <>
      <PageHeader
        title={titles[view](
          data.total.toLocaleString("en"),
          data.total === 1 ? "request" : "requests",
        )}
      >
        <TabLinks
          label="Requests by status"
          tabs={(Object.keys(views) as RequestView[]).map((key) => {
            // Other filters stay, except for the status.
            const query = new URLSearchParams(filters);
            query.set("view", key);
            query.delete("status");
            query.delete("page");
            return {
              href: `/requests?${query}`,
              label: views[key].label,
              count: data.view_counts[key],
              current: key === view,
            };
          })}
        />
      </PageHeader>
      <div className="flex items-start gap-4">
        <section aria-label="List" className="panel min-w-0 flex-1 pt-6 lg:basis-2/5">
          <RequestFilters
            key={filters.get("search")}
            current={filters.toString()}
            languages={breakdown?.by_language.map((item) => item.value) ?? []}
          />
          <RequestList data={data} filters={filters} openId={openId} />
        </section>
        {openId && (
          // Stays in view while the list scrolls.
          <section
            aria-label="Chosen request"
            className="sticky top-4 max-h-[calc(100dvh-2rem)] min-w-0 flex-1 overflow-y-auto rounded-3xl bg-card max-lg:hidden lg:basis-3/5"
          >
            <Suspense key={openId} fallback={<Skeleton className="h-96" aria-hidden />}>
              <OpenRequest id={openId} listUrl={`/requests?${filters}`} />
            </Suspense>
          </section>
        )}
      </div>
    </>
  );
}

async function OpenRequest({ id, listUrl }: { id: number; listUrl: string }) {
  const request = await getRequest(String(id));
  if (!request || request === "missing") {
    return (
      <p role="alert" className="panel gutter py-10">
        {request
          ? "This request doesn't exist anymore. Choose another one."
          : "This request couldn't be loaded. Reload this page."}
      </p>
    );
  }
  return <RequestDetails request={request} heading="h2" afterDelete={listUrl} />;
}

export default function RequestsPage({ searchParams }: PageProps<"/requests">) {
  return (
    <Suspense fallback={<Skeleton className="h-96" aria-hidden />}>
      <Results searchParams={searchParams} />
    </Suspense>
  );
}
