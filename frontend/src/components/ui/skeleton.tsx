import { cn } from "cn"

function Skeleton({ className, ...props }: React.ComponentProps<"div">) {
  return (
    <div
      data-slot="skeleton"
      className={cn("animate-pulse rounded-3xl bg-card", className)}
      {...props}
    />
  )
}

export { Skeleton }
