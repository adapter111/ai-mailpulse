import { DeleteButton } from "@/components/bin/delete-button";
import { RestoreButton } from "@/components/bin/restore-button";
import { Card, CardContent } from "@/components/ui/card";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import { getBin } from "@/lib/api";
import { describeEntry, nameEntry } from "@/lib/audit";
import { binLabels, formatCreatedAt } from "@/lib/labels";
import type { BinItem } from "@/types/api";

const nameItem = (item: BinItem) =>
  item.entry ? `${nameEntry(item.entry)}: ${describeEntry(item.entry)}` : (item.name ?? "");

export async function BinTable() {
  const items = await getBin();

  if (!items) {
    return (
      <p role="alert" className="text-sm text-muted-foreground">
        The bin couldn&apos;t be loaded. Check that the backend is running, then reload this page.
      </p>
    );
  }

  if (items.length === 0) {
    return (
      <p className="rounded-xl border border-dashed px-6 py-12 text-center text-sm text-muted-foreground">
        The bin is empty.
      </p>
    );
  }

  return (
    <Card>
      <CardContent>
        <Table>
          <TableHeader>
            <TableRow>
              <TableHead>Type</TableHead>
              <TableHead>Name</TableHead>
              <TableHead>Deleted</TableHead>
              <TableHead>Can be restored until</TableHead>
              <TableHead>
                <span className="sr-only">Restore or delete for good</span>
              </TableHead>
            </TableRow>
          </TableHeader>
          <TableBody>
            {items.map((item) => (
              <TableRow key={`${item.kind}-${item.id}`}>
                <TableCell className="text-muted-foreground">{binLabels[item.kind]}</TableCell>
                <TableCell className="max-w-96 min-w-40 break-words whitespace-normal">
                  {nameItem(item)}
                </TableCell>
                <TableCell className="tabular-nums">{formatCreatedAt(item.deleted_at)}</TableCell>
                <TableCell className="tabular-nums">{formatCreatedAt(item.expires_at)}</TableCell>
                <TableCell>
                  <div className="flex items-center justify-end gap-2">
                    <RestoreButton kind={item.kind} id={item.id} name={nameItem(item)} />
                    <DeleteButton kind={item.kind} id={item.id} name={nameItem(item)} forGood />
                  </div>
                </TableCell>
              </TableRow>
            ))}
          </TableBody>
        </Table>
      </CardContent>
    </Card>
  );
}
