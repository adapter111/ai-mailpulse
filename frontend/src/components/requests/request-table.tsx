import Link from "next/link";

import { DeleteButton } from "@/components/bin/delete-button";
import { PageLinks } from "@/components/page-links";
import { PriorityBadge, ReviewBadge } from "@/components/requests/badges";
import { Card, CardContent, CardFooter } from "@/components/ui/card";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import { getRequests } from "@/lib/api";
import {
  categoryLabels,
  formatSentAt,
  languageLabel,
  sentimentLabels,
  statusLabels,
} from "@/lib/labels";

export async function RequestTable({ filters }: { filters: URLSearchParams }) {
  const data = await getRequests(filters.toString());

  if (!data) {
    return (
      <p role="alert" className="text-sm text-muted-foreground">
        The requests couldn&apos;t be loaded. Check that the backend is running, then reload this
        page.
      </p>
    );
  }

  if (data.total === 0) {
    return (
      <p className="rounded-xl border border-dashed px-6 py-12 text-center text-sm text-muted-foreground">
        {filters.size > 0 ? (
          "No requests match these filters."
        ) : (
          <>
            No requests yet.{" "}
            <Link href="/imports" className="text-foreground underline underline-offset-4">
              Import a CSV file
            </Link>{" "}
            to get started.
          </>
        )}
      </p>
    );
  }

  return (
    <Card>
      <CardContent>
        <Table>
          <TableHeader>
            <TableRow>
              <TableHead>Request</TableHead>
              <TableHead>Category</TableHead>
              <TableHead>Priority</TableHead>
              <TableHead>Sentiment</TableHead>
              <TableHead>Status</TableHead>
              <TableHead>Sent</TableHead>
              <TableHead>
                <span className="sr-only">Delete</span>
              </TableHead>
            </TableRow>
          </TableHeader>
          <TableBody>
            {data.items.map((item) => (
              <TableRow key={item.id} className="relative">
                <TableCell className="max-w-96 min-w-64 whitespace-normal">
                  {/* The link covers the whole row. */}
                  <Link
                    href={`/requests/${item.id}`}
                    className="line-clamp-2 font-medium after:absolute after:inset-0"
                  >
                    {item.summary ?? item.customer_message}
                  </Link>
                  <span className="mt-1 flex flex-wrap items-center gap-2 text-xs text-muted-foreground">
                    {item.external_id && (
                      <span className="max-w-40 truncate">{item.external_id}</span>
                    )}
                    {item.language && item.language !== "en" && (
                      <span>{languageLabel(item.language)}</span>
                    )}
                    {item.needs_review && <ReviewBadge />}
                  </span>
                </TableCell>
                <TableCell>{item.category ? categoryLabels[item.category] : "–"}</TableCell>
                <TableCell>
                  <PriorityBadge priority={item.priority} />
                </TableCell>
                <TableCell>{item.sentiment ? sentimentLabels[item.sentiment] : "–"}</TableCell>
                <TableCell>{statusLabels[item.status]}</TableCell>
                <TableCell className="tabular-nums">{formatSentAt(item.submitted_at)}</TableCell>
                <TableCell className="text-right">
                  <DeleteButton
                    kind="request"
                    id={item.id}
                    name={item.external_id ?? item.summary ?? item.customer_message}
                  />
                </TableCell>
              </TableRow>
            ))}
          </TableBody>
        </Table>
      </CardContent>
      <CardFooter className="flex-wrap justify-between gap-2 text-sm">
        <span className="text-muted-foreground tabular-nums">
          {data.total.toLocaleString("en")} {data.total === 1 ? "request" : "requests"}, page{" "}
          {data.page} of {data.pages}
        </span>
        <PageLinks path="/requests" filters={filters} page={data.page} pages={data.pages} />
      </CardFooter>
    </Card>
  );
}
