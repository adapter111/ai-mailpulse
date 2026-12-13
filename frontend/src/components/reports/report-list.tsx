import Link from "next/link";

import { DeleteButton } from "@/components/bin/delete-button";
import {
  Card,
  CardAction,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { getReports } from "@/lib/api";
import { formatCreatedAt } from "@/lib/labels";

export async function ReportList() {
  const reports = await getReports();

  if (!reports) {
    return (
      <p role="alert" className="panel gutter py-10">
        The reports couldn&apos;t be loaded. Check that the backend is running, then reload this
        page.
      </p>
    );
  }

  if (reports.length === 0) {
    return (
      <p className="panel gutter py-10">
        No reports yet. Import and analyze some requests, then create a report.
      </p>
    );
  }

  return (
    <ul className="flex flex-col gap-4">
      {reports.map((report) => (
        <li key={report.id}>
          <Card className="relative transition-colors has-[a:hover]:bg-muted">
            <CardHeader>
              <CardTitle className="break-words">
                {/* The link covers the whole card. */}
                <Link
                  href={`/reports/${report.id}`}
                  className="outline-none after:absolute after:inset-0 after:rounded-3xl focus-visible:after:ring-2 focus-visible:after:ring-ring"
                >
                  {report.title}
                </Link>
              </CardTitle>
              <CardDescription>{formatCreatedAt(report.created_at)}</CardDescription>
              <CardAction>
                <DeleteButton
                  kind="report"
                  id={report.id}
                  name={`${report.title}, ${formatCreatedAt(report.created_at)}`}
                />
              </CardAction>
            </CardHeader>
            <CardContent className="line-clamp-3 max-w-4xl">{report.executive_summary}</CardContent>
          </Card>
        </li>
      ))}
    </ul>
  );
}
