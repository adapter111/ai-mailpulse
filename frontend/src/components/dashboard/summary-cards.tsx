import Link from "next/link";

import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";
import { getDashboardSummary } from "@/lib/api";

const metrics = [
  {
    key: "total_requests",
    label: "Total requests",
    hint: "Across all imports",
    href: "/requests",
  },
  {
    key: "open_requests",
    label: "Open requests",
    hint: "New or in progress",
    href: null,
  },
  {
    key: "needs_review",
    label: "Needs review",
    hint: "Flagged by AI for a person",
    href: "/requests?needs_review=true",
  },
  { key: "total_imports", label: "CSV imports", hint: "Files uploaded", href: "/imports" },
] as const;

const gridClass = "grid gap-4 sm:grid-cols-2 xl:grid-cols-4";

export async function SummaryCards() {
  const summary = await getDashboardSummary();

  if (!summary) {
    return (
      <Card role="alert">
        <CardHeader>
          <CardTitle>Statistics are unavailable</CardTitle>
          <CardDescription>
            The backend didn&apos;t return any data. Check that the API and database are running,
            then reload this page.
          </CardDescription>
        </CardHeader>
      </Card>
    );
  }

  return (
    <div className={gridClass}>
      {metrics.map(({ key, label, hint, href }) => (
        <Card key={key} className="relative has-[a:hover]:bg-muted/50">
          <CardHeader>
            <CardDescription>
              {href ? (
                // The link covers the whole card.
                <Link href={href} className="after:absolute after:inset-0">
                  {label}
                </Link>
              ) : (
                label
              )}
            </CardDescription>
            <CardTitle className="text-3xl font-semibold tabular-nums">
              {summary[key].toLocaleString("en")}
            </CardTitle>
          </CardHeader>
          <CardContent className="text-xs text-muted-foreground">{hint}</CardContent>
        </Card>
      ))}
    </div>
  );
}

export function SummaryCardsSkeleton() {
  return (
    <div className={gridClass} aria-hidden>
      {metrics.map(({ key }) => (
        <Skeleton key={key} className="h-32 rounded-xl" />
      ))}
    </div>
  );
}
