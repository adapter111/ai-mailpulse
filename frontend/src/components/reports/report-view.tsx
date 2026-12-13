import { Download, TriangleAlert } from "lucide-react";

import { ActionCard } from "@/components/actions/action-card";
import { DeleteButton } from "@/components/bin/delete-button";
import { TrendList } from "@/components/dashboard/trend-list";
import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert";
import { buttonVariants } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { formatCreatedAt, formatDay } from "@/lib/labels";
import { cn } from "@/lib/utils";
import type { ReportDetail } from "@/types/api";

function Section({ title, children }: { title: string; children: React.ReactNode }) {
  return (
    <section className="flex flex-col gap-2">
      <h2 className="font-medium">{title}</h2>
      {children}
    </section>
  );
}

function List({ items }: { items: string[] }) {
  return (
    <ul className="flex list-disc flex-col gap-1.5 pl-5">
      {items.map((item) => (
        <li key={item}>{item}</li>
      ))}
    </ul>
  );
}

export function ReportView({ report }: { report: ReportDetail }) {
  const { content, statistics } = report;
  const figures = [
    ["Requests", statistics.total_requests],
    ["Analyzed", statistics.analyzed_requests],
    ["Open", statistics.open_requests],
    ["Need review", statistics.needs_review],
  ] as const;

  return (
    <>
      <header className="flex flex-wrap items-start justify-between gap-3">
        <div className="min-w-0">
          <h1 className="text-2xl font-semibold tracking-tight break-words">{report.title}</h1>
          <p className="text-sm text-muted-foreground">
            {statistics.first_date &&
              statistics.last_date &&
              `Requests from ${formatDay(statistics.first_date)} to ${formatDay(statistics.last_date)}. `}
            Created {formatCreatedAt(report.created_at)}.
          </p>
        </div>
        <div className="flex flex-wrap gap-2">
          {(["pdf", "md"] as const).map((format) => (
            <a
              key={format}
              href={`/api/reports/${report.id}/export?format=${format}`}
              download
              className={cn(buttonVariants({ variant: "outline" }))}
            >
              <Download aria-hidden />
              {format === "pdf" ? "PDF" : "Markdown"}
            </a>
          ))}
          <DeleteButton kind="report" id={report.id} name={report.title} redirectTo="/reports" />
        </div>
      </header>

      {statistics.unverified_numbers.length > 0 && (
        <Alert>
          <TriangleAlert aria-hidden />
          <AlertTitle>Check the numbers before sharing</AlertTitle>
          <AlertDescription>
            The text contains numbers that aren&apos;t among the calculated figures:{" "}
            {statistics.unverified_numbers.join(", ")}.
          </AlertDescription>
        </Alert>
      )}

      <Card>
        <CardHeader>
          <CardTitle>Executive summary</CardTitle>
        </CardHeader>
        <CardContent className="flex flex-col gap-5">
          <p className="text-base">{report.executive_summary}</p>
          <dl className="grid grid-cols-2 gap-3 sm:grid-cols-4">
            {figures.map(([label, value]) => (
              <div key={label} className="flex flex-col-reverse rounded-lg border px-3 py-2">
                <dt className="text-xs text-muted-foreground">{label}</dt>
                <dd className="text-xl font-semibold tabular-nums">{value}</dd>
              </div>
            ))}
          </dl>
        </CardContent>
      </Card>

      <Card>
        <CardContent className="flex flex-col gap-6">
          <Section title="Key problems">
            <ul className="flex flex-col gap-3">
              {content.key_problems.map((problem) => (
                <li key={problem.title}>
                  <span className="font-medium">{problem.title}</span>
                  <span className="block text-muted-foreground">{problem.detail}</span>
                </li>
              ))}
            </ul>
          </Section>
          <Section title="Customer sentiment">
            <p>{content.sentiment_overview}</p>
          </Section>
          <Section title="Trends">
            <p>{content.trend_overview}</p>
            {statistics.trends.length > 0 && (
              <div className="mt-2 max-w-sm">
                <TrendList trends={statistics.trends} />
              </div>
            )}
          </Section>
          <Section title="Risks">
            <List items={content.risks} />
          </Section>
          <Section title="Recommendations">
            <List items={content.recommendations} />
          </Section>
        </CardContent>
      </Card>

      <Section title="Suggested actions">
        <ul className="flex flex-col gap-4">
          {report.actions.map((action) => (
            <li key={action.id}>
              <ActionCard action={action} />
            </li>
          ))}
        </ul>
      </Section>
    </>
  );
}
