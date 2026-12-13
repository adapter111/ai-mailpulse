import Link from "next/link";

import { buttonVariants } from "@/components/ui/button";
import { cn } from "@/lib/utils";

/** Previous and Next links for a list that is split into pages. */
export function PageLinks({
  path,
  filters,
  page,
  pages,
}: {
  path: string;
  filters: URLSearchParams;
  page: number;
  pages: number;
}) {
  const pageLink = (target: number, label: string) => {
    const query = new URLSearchParams(filters);
    query.set("page", String(target));
    return (
      <Link href={`${path}?${query}`} className={cn(buttonVariants({ variant: "outline" }))}>
        {label}
      </Link>
    );
  };

  return (
    <nav aria-label="Pages" className="flex gap-2">
      {page > 1 && pageLink(page - 1, "Previous")}
      {page < pages && pageLink(page + 1, "Next")}
    </nav>
  );
}
