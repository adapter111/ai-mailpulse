import { DeleteButton } from "@/components/bin/delete-button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import { getImports } from "@/lib/api";
import { formatCreatedAt } from "@/lib/labels";

export async function ImportHistory() {
  const imports = await getImports();

  return (
    <Card>
      <CardHeader>
        <CardTitle>Import history</CardTitle>
      </CardHeader>
      <CardContent>
        {!imports ? (
          <p role="alert" className="text-sm text-muted-foreground">
            The import history couldn&apos;t be loaded. Check that the backend is running, then
            reload this page.
          </p>
        ) : imports.length === 0 ? (
          <p className="text-sm text-muted-foreground">No files imported yet.</p>
        ) : (
          <Table>
            <TableHeader>
              <TableRow>
                <TableHead>File</TableHead>
                <TableHead>Date</TableHead>
                <TableHead className="text-right">Rows</TableHead>
                <TableHead className="text-right">Imported</TableHead>
                <TableHead className="text-right">Duplicates</TableHead>
                <TableHead className="text-right">Rejected</TableHead>
                <TableHead>
                  <span className="sr-only">Delete</span>
                </TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {imports.map((item) => (
                <TableRow key={item.id}>
                  <TableCell className="max-w-60 truncate font-medium" title={item.filename}>
                    {item.filename}
                  </TableCell>
                  <TableCell>{formatCreatedAt(item.created_at)}</TableCell>
                  <TableCell className="text-right tabular-nums">{item.total_records}</TableCell>
                  <TableCell className="text-right tabular-nums">
                    {item.processed_records}
                  </TableCell>
                  <TableCell className="text-right tabular-nums">
                    {item.duplicate_records}
                  </TableCell>
                  <TableCell className="text-right tabular-nums">{item.failed_records}</TableCell>
                  <TableCell className="text-right">
                    <DeleteButton kind="import" id={item.id} name={item.filename} />
                  </TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
        )}
      </CardContent>
    </Card>
  );
}

export function ImportHistorySkeleton() {
  return <Skeleton className="h-40 rounded-xl" aria-hidden />;
}
