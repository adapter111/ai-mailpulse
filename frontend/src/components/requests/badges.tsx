import { Badge } from "@/components/ui/badge";
import { priorityLabels } from "@/lib/labels";
import type { Priority } from "@/types/api";

/** Urgent priorities stand out with the brand color. */
export function PriorityBadge({ priority }: { priority: Priority }) {
  const label = priorityLabels[priority];
  if (priority === "critical") return <Badge>{label}</Badge>;
  if (priority === "high") return <Badge variant="outline">{label}</Badge>;
  return <span>{label}</span>;
}

export function ReviewBadge() {
  return <Badge variant="outline">Needs review</Badge>;
}
