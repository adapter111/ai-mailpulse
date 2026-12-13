"use client";

import { useState } from "react";
import {
  CartesianGrid,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

import { Card, CardAction, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { NativeSelect, NativeSelectOption } from "@/components/ui/native-select";
import { categoryLabels, formatDay } from "@/lib/labels";
import type { Category, TrendOverview } from "@/types/api";

type Props = { weeks: TrendOverview["weeks"] };

export function WeeklyChart({ weeks }: Props) {
  const [selected, setSelected] = useState<Category | "all">("all");
  const data = weeks.map((week) => ({
    week: formatDay(week.start),
    range: `${formatDay(week.start)} – ${formatDay(week.end)}`,
    count: selected === "all" ? week.total : week.by_category[selected],
  }));

  return (
    <Card className="lg:col-span-2">
      <CardHeader>
        <CardTitle>Requests per week</CardTitle>
        <CardAction>
          <NativeSelect
            size="sm"
            aria-label="Category shown in the weekly chart"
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
        </CardAction>
      </CardHeader>
      <CardContent>
        <div className="h-64" aria-hidden>
          <ResponsiveContainer width="100%" height="100%">
            <LineChart data={data} margin={{ top: 8, right: 16, bottom: 0, left: 0 }}>
              <CartesianGrid vertical={false} stroke="var(--border)" />
              <XAxis
                dataKey="week"
                tickLine={false}
                axisLine={{ stroke: "var(--border)" }}
                tick={{ fill: "var(--muted-foreground)", fontSize: 12 }}
                tickMargin={8}
                minTickGap={16}
              />
              <YAxis
                width={32}
                allowDecimals={false}
                domain={[0, "auto"]}
                tickLine={false}
                axisLine={false}
                tick={{ fill: "var(--muted-foreground)", fontSize: 12 }}
              />
              <Tooltip
                cursor={{ stroke: "var(--muted-foreground)" }}
                content={({ active, payload }) => {
                  const point = active ? (payload?.[0]?.payload as (typeof data)[0]) : undefined;
                  return point ? (
                    <div className="rounded-md border bg-popover px-2.5 py-1.5 text-xs text-popover-foreground shadow-md">
                      <strong className="block text-sm font-semibold tabular-nums">
                        {point.count} {point.count === 1 ? "request" : "requests"}
                      </strong>
                      {point.range}
                    </div>
                  ) : null;
                }}
              />
              <Line
                dataKey="count"
                stroke="var(--chart-1)"
                strokeWidth={2}
                dot={{ r: 4, fill: "var(--chart-1)", stroke: "var(--card)", strokeWidth: 2 }}
                activeDot={{ r: 5, stroke: "var(--card)", strokeWidth: 2 }}
                isAnimationActive={false}
              />
            </LineChart>
          </ResponsiveContainer>
        </div>
        {/* The same numbers for screen readers. */}
        <table className="sr-only">
          <caption>Requests per week</caption>
          <thead>
            <tr>
              <th>Week</th>
              <th>Requests</th>
            </tr>
          </thead>
          <tbody>
            {data.map((row) => (
              <tr key={row.range}>
                <td>{row.range}</td>
                <td>{row.count}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </CardContent>
    </Card>
  );
}
