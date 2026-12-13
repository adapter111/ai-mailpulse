import { categoryLabels } from "@/lib/labels";
import type { Category, Trend, TrendOverview } from "@/types/api";

const numbers = ["zero", "one", "two", "three", "four", "five", "six", "seven", "eight"];

/** "four weeks", or "week" for a single one. */
export const weeksText = (count: number) =>
  count === 1 ? "week" : `${numbers[count] ?? count} weeks`;

/** The change worth putting in the headline: a category if one changed, or else the total. */
export function findMainTrend(trends: Trend[]): Trend | undefined {
  const bySize = trends.toSorted(
    (a, b) => Math.abs(b.recent - b.previous) - Math.abs(a.recent - a.previous),
  );
  const categories = bySize.filter((trend) => trend.kind === "category");
  return (
    categories.find((trend) => trend.direction === "rising") ??
    categories[0] ??
    bySize.find((trend) => trend.kind === "total")
  );
}

function describeChange({ previous, recent, change_percent: percent, direction }: Trend): string {
  if (previous === 0 || percent === null) return "are new";
  if (direction === "falling") return `are down ${Math.abs(percent)}%`;
  for (const [times, word] of [
    [3, "tripled"],
    [2, "doubled"],
  ] as const) {
    if (recent >= times * previous) {
      // From four times on, "more than tripled" would undersell it.
      if (recent >= 4 * previous) break;
      return `have ${recent > times * previous ? "more than " : ""}${word}`;
    }
  }
  return `are up ${percent}%`;
}

/** A sentence such as "Delivery requests have more than tripled in four weeks". */
export function writeHeadline(trend: Trend, { period_weeks: weeks }: TrendOverview): string {
  const subject =
    trend.kind === "category" ? `${categoryLabels[trend.value as Category]} requests` : "Requests";
  return `${subject} ${describeChange(trend)} in ${weeks === 1 ? "a week" : weeksText(weeks)}`;
}
