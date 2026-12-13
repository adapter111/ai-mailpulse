import { TrendingDown, TrendingUp } from "lucide-react";

import { trendLabel } from "@/lib/labels";
import type { Trend } from "@/types/api";

export function TrendList({ trends }: { trends: Trend[] }) {
  return (
    <ul className="flex flex-col gap-3">
      {trends.map((trend) => {
        const Icon = trend.direction === "rising" ? TrendingUp : TrendingDown;
        return (
          <li key={`${trend.kind}-${trend.value}`} className="flex items-center gap-3">
            <Icon className="size-4 shrink-0" aria-label={trend.direction} />
            <span className="flex-1">{trendLabel(trend)}</span>
            <span className="text-right">
              <span className="block">
                {trend.change_percent === null
                  ? "New"
                  : `${trend.change_percent > 0 ? "+" : ""}${trend.change_percent}%`}
              </span>
              <span className="block text-sm text-muted-foreground">
                {trend.previous} → {trend.recent}
              </span>
            </span>
          </li>
        );
      })}
    </ul>
  );
}
