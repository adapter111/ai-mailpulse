import { DeleteButton } from "@/components/bin/delete-button";
import { RestoreButton } from "@/components/bin/restore-button";
import { SelectBox, Selection } from "@/components/bin/selection";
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
      <p role="alert" className="panel gutter py-10">
        The bin couldn&apos;t be loaded. Check that the backend is running, then reload this page.
      </p>
    );
  }

  if (items.length === 0) {
    return <p className="panel gutter py-10">The bin is empty.</p>;
  }

  // The backend sends at most this many of each type.
  const isCut = Object.keys(binLabels).some(
    (kind) => items.filter((item) => item.kind === kind).length >= 500,
  );

  return (
    <div className="panel overflow-hidden pt-5 pb-2">
      <Selection
        items={items.map(({ kind, id }) => ({ kind, id }))}
        nouns={["item", "items"]}
        inBin
      >
        <Table className="table-gutter">
          <TableHeader>
            <TableRow>
              <TableHead className="w-8">
                <span className="sr-only">Select</span>
              </TableHead>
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
              <TableRow key={`${item.kind}-${item.id}`} className="has-checked:bg-muted">
                <TableCell>
                  <SelectBox kind={item.kind} id={item.id} name={nameItem(item)} />
                </TableCell>
                <TableCell>{binLabels[item.kind]}</TableCell>
                <TableCell className="max-w-96 min-w-40 break-words whitespace-normal">
                  {nameItem(item)}
                </TableCell>
                <TableCell className="text-sm text-muted-foreground">
                  {formatCreatedAt(item.deleted_at)}
                </TableCell>
                <TableCell className="text-sm text-muted-foreground">
                  {formatCreatedAt(item.expires_at)}
                </TableCell>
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
      </Selection>
      {isCut && (
        <p className="gutter border-t py-5">
          This page shows at most 500 of each type. The rest appears once you restore or delete some
          of these.
        </p>
      )}
    </div>
  );
}
