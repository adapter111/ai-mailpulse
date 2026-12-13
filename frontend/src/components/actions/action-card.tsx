import Link from "next/link";

import { ApprovalButtons } from "@/components/actions/approval-buttons";
import { PriorityBadge } from "@/components/requests/badges";
import { Card, CardAction, CardContent, CardFooter, CardHeader, CardTitle } from "@/components/ui/card";
import { categoryLabels } from "@/lib/labels";
import type { ActionItem } from "@/types/api";

export function ActionCard({ action }: { action: ActionItem }) {
  const { category, count, percent, trend } = action.source_data;

  return (
    <Card>
      <CardHeader>
        <CardTitle>{action.title}</CardTitle>
        <CardAction>
          <PriorityBadge priority={action.priority} />
        </CardAction>
      </CardHeader>
      <CardContent className="flex flex-col gap-3">
        <p>{action.description}</p>
        <p>
          <span className="font-medium">Next step:</span> {action.suggested_next_step}
        </p>
        {category && (
          <p className="text-muted-foreground">
            Based on{" "}
            <Link
              href={`/requests?view=all&category=${category}`}
              className="underline underline-offset-4 hover:text-foreground"
            >
              {categoryLabels[category]}
            </Link>
            : {count} requests ({percent}%)
            {trend && `, ${trend.direction} from ${trend.previous} to ${trend.recent}`}.
          </p>
        )}
      </CardContent>
      <CardFooter>
        <ApprovalButtons id={action.id} status={action.approval_status} />
      </CardFooter>
    </Card>
  );
}
