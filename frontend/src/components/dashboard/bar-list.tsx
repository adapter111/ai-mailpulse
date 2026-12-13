import Link from "next/link";

import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import type { Share } from "@/types/api";

type Props<T extends string> = {
  title: string;
  /** The Requests page filter that each bar links to. */
  filter: string;
  labels: Record<T, string>;
  items: Share<T>[];
};

/** A bar chart where every bar shows its count and opens the matching requests. */
export function BarList<T extends string>({ title, filter, labels, items }: Props<T>) {
  const largest = Math.max(...items.map((item) => item.count));

  return (
    <Card>
      <CardHeader>
        <CardTitle>{title}</CardTitle>
      </CardHeader>
      <CardContent>
        {largest === 0 ? (
          <p className="text-sm text-muted-foreground">
            No data yet. Analyze some requests to fill this chart.
          </p>
        ) : (
          <ul className="flex flex-col">
            {items.map(({ value, count, percent }) => (
              <li key={value}>
                <Link
                  href={`/requests?view=all&${filter}=${value}`}
                  aria-label={`${labels[value]}: ${count} requests, ${percent}%`}
                  className="group relative grid grid-cols-[8.5rem_1fr] items-center gap-3 rounded-md px-1 py-1.5 outline-none hover:bg-muted focus-visible:ring-3 focus-visible:ring-ring/50"
                >
                  <span className="text-muted-foreground group-hover:text-foreground">
                    {labels[value]}
                  </span>
                  <span className="flex items-center gap-2 border-l">
                    {/* 85% leaves room for the number beside the longest bar. */}
                    <span
                      className="h-4 rounded-r bg-chart-1"
                      style={{ width: `${(count / largest) * 85}%` }}
                    />
                    <span className="tabular-nums">{count}</span>
                  </span>
                  <span
                    aria-hidden
                    className="pointer-events-none absolute -top-7 right-1 z-10 hidden rounded-md border bg-popover px-2 py-1 text-xs whitespace-nowrap text-popover-foreground shadow-md group-hover:block group-focus-visible:block"
                  >
                    <strong className="font-semibold tabular-nums">{percent}%</strong> of analyzed
                    requests
                  </span>
                </Link>
              </li>
            ))}
          </ul>
        )}
      </CardContent>
    </Card>
  );
}
