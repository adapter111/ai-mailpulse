import { Badge } from "@/components/ui/badge";
import { Skeleton } from "@/components/ui/skeleton";
import { getHealth } from "@/lib/api";

export async function SystemStatus() {
  const health = await getHealth();

  if (!health) return <Badge variant="destructive">API offline</Badge>;

  return (
    <>
      <Badge variant={health.database ? "secondary" : "destructive"}>
        {health.database ? "Database connected" : "Database offline"}
      </Badge>
      <Badge variant={health.gemini_configured ? "secondary" : "outline"}>
        {health.gemini_configured ? "Gemini key set" : "Gemini key missing"}
      </Badge>
    </>
  );
}

export function SystemStatusSkeleton() {
  return <Skeleton className="h-5 w-56 rounded-full" aria-hidden />;
}
