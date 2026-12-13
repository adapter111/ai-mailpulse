import Link from "next/link";

import { DeleteButton } from "@/components/bin/delete-button";
import { SelectBox, Selection } from "@/components/bin/selection";
import { PageLinks } from "@/components/page-links";
import { Card, CardContent, CardFooter } from "@/components/ui/card";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import { getAudit } from "@/lib/api";
import { describeEntry, nameEntry } from "@/lib/audit";
import { entityLabels, formatCreatedAt } from "@/lib/labels";
import type { AuditListItem } from "@/types/api";

function pageOf({ entity_type: type, entity_id: id }: AuditListItem) {
  if (type === "action") return "/actions";
  return type === "import" ? "/imports" : `/${type}s/${id}`;
}

export async function AuditTable({ filters }: { filters: URLSearchParams }) {
  const data = await getAudit(filters.toString());

  if (!data) {
    return (
      <p role="alert" className="text-sm text-muted-foreground">
        The audit log couldn&apos;t be loaded. Check that the backend is running, then reload this
        page.
      </p>
    );
  }

  if (data.total === 0) {
    return (
      <p className="rounded-xl border border-dashed px-6 py-12 text-center text-sm text-muted-foreground">
        Nothing recorded yet. Changes and decisions will appear here.
      </p>
    );
  }

  const query = new URLSearchParams(filters);
  query.delete("page");

  return (
    <Card>
      <CardContent>
        <Selection
          items={data.items.map(({ id }) => ({ kind: "log", id }))}
          nouns={["log entry", "log entries"]}
          everything={{ total: data.total, kind: "log", path: `/audit/ids?${query}` }}
        >
          <Table>
            <TableHeader>
              <TableRow>
                <TableHead className="w-8">
                  <span className="sr-only">Select</span>
                </TableHead>
                <TableHead>Time</TableHead>
                <TableHead>Record</TableHead>
                <TableHead>What happened</TableHead>
                <TableHead>
                  <span className="sr-only">Delete</span>
                </TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {data.items.map((entry) => (
                <TableRow key={entry.id} className="has-checked:bg-muted">
                  <TableCell>
                    <SelectBox
                      kind="log"
                      id={entry.id}
                      name={`${nameEntry(entry)}: ${describeEntry(entry)}`}
                    />
                  </TableCell>
                  <TableCell className="tabular-nums">
                    {formatCreatedAt(entry.created_at)}
                  </TableCell>
                  <TableCell className="max-w-72 min-w-40 whitespace-normal">
                    <span className="text-muted-foreground">{entityLabels[entry.entity_type]}</span>{" "}
                    {entry.entity_exists ? (
                      <Link
                        href={pageOf(entry)}
                        className="break-words underline-offset-4 hover:underline"
                      >
                        {entry.entity_name ?? entry.entity_id}
                      </Link>
                    ) : (
                      <span className="break-words">
                        {entry.entity_name ?? entry.entity_id} (deleted)
                      </span>
                    )}
                  </TableCell>
                  <TableCell className="min-w-48 whitespace-normal">
                    {describeEntry(entry)}
                  </TableCell>
                  <TableCell className="text-right">
                    <DeleteButton
                      kind="log"
                      id={entry.id}
                      name={`${nameEntry(entry)}: ${describeEntry(entry)}`}
                    />
                  </TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
        </Selection>
      </CardContent>
      <CardFooter className="flex-wrap justify-between gap-2 text-sm">
        <span className="text-muted-foreground tabular-nums">
          {data.total.toLocaleString("en")} {data.total === 1 ? "entry" : "entries"}, page{" "}
          {data.page} of {data.pages}
        </span>
        <PageLinks path="/audit" filters={filters} page={data.page} pages={data.pages} />
      </CardFooter>
    </Card>
  );
}
