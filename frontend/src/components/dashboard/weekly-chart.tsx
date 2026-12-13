"use client";

import { useState } from "react";
import {
  Bar,
  BarChart,
  BarStack,
  LabelList,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

import { NativeSelect, NativeSelectOption } from "@/components/ui/native-select";
import { categoryLabels, formatDay } from "@/lib/labels";
import type { Category, TrendOverview } from "@/types/api";

type Props = {
  weeks: TrendOverview["weeks"];
  /** What is filled in at first. */
  highlight: Category | "all";
};

/** One bar per week for all requests, with one category filled in. */
export function WeeklyChart({ weeks, highlight }: Props) {
  const [selected, setSelected] = useState<Category | "all">(highlight);
  const data = weeks.map((week) => {
    const filled = selected === "all" ? week.total : week.by_category[selected];
    return {
      week: formatDay(week.start),
      range: `${formatDay(week.start)} – ${formatDay(week.end)}`,
      total: week.total,
      filled,
      rest: week.total - filled,
    };
  });
  const name = selected === "all" ? "All requests" : categoryLabels[selected];

  return (
    <div className="flex flex-col gap-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <h2 className="text-lg font-medium">Requests per week</h2>
        <label className="flex items-center gap-2.5 text-muted-foreground">
          <span className="size-2.5 rounded-full bg-brand" aria-hidden />
          Highlighted
          <NativeSelect
            size="sm"
            value={selected}
            onChange={(event) => setSelected(event.target.value as Category | "all")}
          >
            <NativeSelectOption value="all">All requests</NativeSelectOption>
            {Object.entries(categoryLabels).map(([value, label]) => (
              <NativeSelectOption key={value} value={value}>
                {label}
              </NativeSelectOption>
            ))}
          </NativeSelect>
        </label>
      </div>
      <div className="h-80" aria-hidden>
        <ResponsiveContainer width="100%" height="100%">
          <BarChart
            data={data}
            margin={{ top: 28, right: 1, bottom: 0, left: 1 }}
            barCategoryGap="22%"
          >
            <XAxis
              dataKey="week"
              tickLine={false}
              axisLine={false}
              tick={{ fill: "var(--muted-foreground)", fontSize: 13 }}
              tickMargin={10}
              minTickGap={12}
            />
            <YAxis hide domain={[0, "dataMax"]} />
            <Tooltip
              cursor={false}
              content={({ active, payload }) => {
                const point = active ? (payload?.[0]?.payload as (typeof data)[0]) : undefined;
                return point ? (
                  <div className="rounded-xl bg-popover px-3.5 py-2.5 text-sm shadow-md">
                    <strong className="block font-medium">
                      {name}: {point.filled}
                      {selected !== "all" && ` of ${point.total}`}
                    </strong>
                    {point.range}
                  </div>
                ) : null;
              }}
            />
            <BarStack radius={8}>
              <Bar
                dataKey="filled"
                stackId="week"
                fill="var(--brand)"
                maxBarSize={72}
                animationDuration={600}
              />
              <Bar
                dataKey="rest"
                stackId="week"
                fill="var(--input)"
                maxBarSize={72}
                animationDuration={600}
              >
                <LabelList
                  dataKey="total"
                  position="top"
                  offset={10}
                  style={{ fill: "var(--foreground)", fontSize: 15 }}
                />
              </Bar>
            </BarStack>
          </BarChart>
        </ResponsiveContainer>
      </div>
      {/* The same numbers for screen readers. */}
      <table className="sr-only">
        <caption>Requests per week</caption>
        <thead>
          <tr>
            <th>Week</th>
            <th>All requests</th>
            {selected !== "all" && <th>{name}</th>}
          </tr>
        </thead>
        <tbody>
          {data.map((row) => (
            <tr key={row.range}>
              <td>{row.range}</td>
              <td>{row.total}</td>
              {selected !== "all" && <td>{row.filled}</td>}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
