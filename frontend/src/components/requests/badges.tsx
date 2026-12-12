import { Flag, TriangleAlert } from "lucide-react";

import { Badge } from "@/components/ui/badge";
import { priorityLabels } from "@/lib/labels";
import type { Priority } from "@/types/api";

export function PriorityBadge({ priority }: { priority: Priority | null }) {
  if (!priority) return <span className="text-muted-foreground">–</span>;
  const urgent = priority === "critical";
  return (
    <Badge variant={urgent ? "destructive" : priority === "high" ? "secondary" : "outline"}>
      {urgent && <TriangleAlert aria-hidden />}
      {priorityLabels[priority]}
    </Badge>
  );
}

export function ReviewBadge() {
  return (
    <Badge variant="outline">
      <Flag aria-hidden />
      Needs review
    </Badge>
  );
}
