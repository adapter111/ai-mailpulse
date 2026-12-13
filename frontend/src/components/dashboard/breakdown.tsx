"use client";

import Link from "next/link";
import { useState } from "react";

import { tabClass, tabListClass } from "@/components/tab-links";
import { categoryLabels, languageLabel, priorityLabels, sentimentLabels } from "@/lib/labels";
import type { DashboardBreakdown, Share } from "@/types/api";

type Chart = {
  /** The Requests page filter that each bar links to. */
  filter: "category" | "priority" | "sentiment" | "language";
  label: string;
  title: string;
  items: Share<string>[];
  nameOf: (value: string) => string;
};

const nameFrom = (labels: Record<string, string>) => (value: string) => labels[value];

/** What the requests are about, how urgent they are and so on, one at a time. */
export function Breakdown({ data }: { data: DashboardBreakdown }) {
  const charts: Chart[] = [
    {
      filter: "category",
      label: "Category",
      title: "What people write about",
      items: data.by_category.toSorted((a, b) => b.count - a.count),
      nameOf: nameFrom(categoryLabels),
    },
    {
      filter: "priority",
      label: "Priority",
      title: "How urgent it is",
      // Most urgent first.
      items: data.by_priority.toReversed(),
      nameOf: nameFrom(priorityLabels),
    },
    {
      filter: "sentiment",
      label: "Sentiment",
      title: "How customers feel",
      items: data.by_sentiment,
      nameOf: nameFrom(sentimentLabels),
    },
  ];
  if (data.by_language.length > 1) {
    charts.push({
      filter: "language",
      label: "Language",
      title: "Languages they write in",
      items: data.by_language,
      nameOf: languageLabel,
    });
  }
  const [chosen, setChosen] = useState<Chart["filter"]>("category");
  const { filter, title, items, nameOf } =
    charts.find((chart) => chart.filter === chosen) ?? charts[0];
  const largest = Math.max(...items.map((item) => item.count));

  const count = (shares: Share<string>[]) => shares.reduce((sum, item) => sum + item.count, 0);
  // Every result has a sentiment, but older ones have no language.
  const withoutLanguage = count(data.by_sentiment) - count(data.by_language);

  return (
    <section aria-label="Breakdown" className="panel gutter flex min-w-0 flex-col gap-6 py-7">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <h2 className="text-lg font-medium">{title}</h2>
        <div role="group" aria-label="Break down by" className={tabListClass}>
          {charts.map((chart) => (
            <button
              key={chart.filter}
              type="button"
              aria-pressed={chart.filter === filter}
              onClick={() => setChosen(chart.filter)}
              className={tabClass(chart.filter === filter)}
            >
              {chart.label}
            </button>
          ))}
        </div>
      </div>
      {largest === 0 ? (
        <p>No data yet. Analyze some requests to fill this chart.</p>
      ) : (
        // The key makes the bars grow again for another chart.
        <ul key={filter} className="flex flex-col">
          {items.map(({ value, count: number, percent }) => (
            <li key={value}>
              <Link
                href={`/requests?view=all&${filter}=${value}`}
                aria-label={`${nameOf(value)}: ${number} requests, ${percent}%`}
                title={`${percent}% of analyzed requests`}
                className="group grid grid-cols-[8.5rem_1fr_3rem] items-center gap-3 py-2.5 underline-offset-4 outline-none focus-visible:underline sm:grid-cols-[10rem_1fr_3rem]"
              >
                <span>{nameOf(value)}</span>
                <span
                  className={`h-3 min-w-1 origin-left rounded-full transition-colors group-hover:bg-brand motion-safe:animate-grow-x ${number === largest ? "bg-brand" : "bg-input"}`}
                  style={{ width: `${(number / largest) * 100}%` }}
                />
                <span className="text-right">{number.toLocaleString("en")}</span>
              </Link>
            </li>
          ))}
        </ul>
      )}
      {filter === "language" && withoutLanguage > 0 && (
        <p>
          {withoutLanguage.toLocaleString("en")} requests aren&apos;t in this chart because they
          were analyzed before languages were added. Analyze them again to include them.
        </p>
      )}
      {data.uncategorized > 0 && (
        <p>
          {data.uncategorized.toLocaleString("en")} requests aren&apos;t in this chart because they
          haven&apos;t been analyzed yet.
        </p>
      )}
    </section>
  );
}
