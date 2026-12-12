import type { Metadata } from "next";
import Link from "next/link";
import { notFound } from "next/navigation";
import { Suspense } from "react";

import { RequestDetails } from "@/components/requests/request-details";
import { Skeleton } from "@/components/ui/skeleton";
import { getRequest } from "@/lib/api";

export const metadata: Metadata = { title: "Request · AI Business Operations Assistant" };

async function Details({ params }: Pick<PageProps<"/requests/[id]">, "params">) {
  const request = await getRequest((await params).id);
  if (request === "missing") notFound();
  if (!request) {
    return (
      <p role="alert" className="text-sm text-muted-foreground">
        This request couldn&apos;t be loaded. Check that the backend is running, then reload this
        page.
      </p>
    );
  }
  return <RequestDetails request={request} />;
}

export default function RequestPage({ params }: PageProps<"/requests/[id]">) {
  return (
    <div className="mx-auto flex max-w-4xl flex-col gap-6">
      <Link
        href="/requests"
        className="text-sm text-muted-foreground underline-offset-4 hover:underline"
      >
        ← All requests
      </Link>
      <Suspense fallback={<Skeleton className="h-96 rounded-xl" aria-hidden />}>
        <Details params={params} />
      </Suspense>
    </div>
  );
}
