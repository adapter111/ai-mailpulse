import type { Metadata } from "next";
import { notFound } from "next/navigation";
import { Suspense } from "react";

import { BackLink } from "@/components/layout/back-link";
import { RequestDetails } from "@/components/requests/request-details";
import { Skeleton } from "@/components/ui/skeleton";
import { getRequest } from "@/lib/api";

export const metadata: Metadata = { title: "Request" };

async function Details({ params }: Pick<PageProps<"/requests/[id]">, "params">) {
  const request = await getRequest((await params).id);
  if (request === "missing") notFound();
  if (!request) {
    return (
      <p role="alert" className="panel gutter py-10">
        This request couldn&apos;t be loaded. Check that the backend is running, then reload this
        page.
      </p>
    );
  }
  return <RequestDetails request={request} />;
}

export default function RequestPage({ params }: PageProps<"/requests/[id]">) {
  return (
    <>
      <BackLink href="/requests">All requests</BackLink>
      <Suspense fallback={<Skeleton className="h-96" aria-hidden />}>
        <Details params={params} />
      </Suspense>
    </>
  );
}
