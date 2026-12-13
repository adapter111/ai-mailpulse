import Link from "next/link";

import { cn } from "@/lib/utils";

/** The look of a row of buttons in one pill, of which one is chosen. Also used by buttons. */
export const tabListClass =
  "flex w-fit max-w-full gap-0.5 overflow-x-auto rounded-full bg-muted p-1";
export const tabClass = (current: boolean) =>
  cn(
    "flex min-h-9 shrink-0 cursor-pointer items-center gap-1.5 rounded-full px-2 text-sm text-muted-foreground outline-none sm:gap-2 sm:px-4 sm:text-[0.9375rem] transition-colors hover:text-foreground focus-visible:inset-ring-2 focus-visible:inset-ring-ring",
    current && "bg-background text-foreground shadow-xs",
  );

type Tab = { href: string; label: string; count?: number; current: boolean };

/** Links that switch between parts of a list. */
export function TabLinks({ label, tabs }: { label: string; tabs: Tab[] }) {
  return (
    <nav aria-label={label} className={tabListClass}>
      {tabs.map(({ href, label: text, count, current }) => (
        <Link
          key={text}
          href={href}
          aria-current={current ? "page" : undefined}
          className={tabClass(current)}
        >
          {text}
          {count !== undefined && <span>{count.toLocaleString("en")}</span>}
        </Link>
      ))}
    </nav>
  );
}
