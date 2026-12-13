"use client";

import {
  ClipboardCheck,
  FileText,
  History,
  Inbox,
  LayoutDashboard,
  Sparkles,
  Trash2,
  Upload,
} from "lucide-react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { Suspense } from "react";

import { ThemeToggle } from "@/components/layout/theme-toggle";
import { cn } from "@/lib/utils";

const pages = [
  { label: "Dashboard", icon: LayoutDashboard, href: "/" },
  { label: "Requests", icon: Inbox, href: "/requests" },
  { label: "Imports", icon: Upload, href: "/imports" },
  { label: "Reports", icon: FileText, href: "/reports" },
  { label: "Action Center", icon: ClipboardCheck, href: "/actions" },
  { label: "Audit log", icon: History, href: "/audit" },
  { label: "Bin", icon: Trash2, href: "/bin" },
];

const itemClass = "flex shrink-0 items-center gap-2.5 rounded-md px-3 py-2 text-sm";

function PageLinks({ pathname }: { pathname: string | null }) {
  return pages.map(({ label, icon: Icon, href }) => {
    const current = href === "/" ? pathname === href : pathname?.startsWith(href);
    return (
      <Link
        key={href}
        href={href}
        aria-current={current ? "page" : undefined}
        className={cn(
          itemClass,
          "hover:bg-sidebar-accent",
          current && "bg-sidebar-accent font-medium text-sidebar-accent-foreground",
        )}
      >
        <Icon className="size-4" aria-hidden />
        {label}
      </Link>
    );
  });
}

function CurrentPageLinks() {
  return <PageLinks pathname={usePathname()} />;
}

export function Sidebar() {
  return (
    <aside className="relative border-b bg-sidebar text-sidebar-foreground md:sticky md:top-0 md:flex md:h-dvh md:w-60 md:shrink-0 md:flex-col md:border-r md:border-b-0">
      <div className="flex items-center gap-2.5 px-5 pt-4 pb-2 md:py-5">
        <span className="flex size-8 shrink-0 items-center justify-center rounded-lg bg-primary text-primary-foreground">
          <Sparkles className="size-4" aria-hidden />
        </span>
        <span className="text-sm leading-tight font-semibold">
          AI Business Operations Assistant
        </span>
      </div>
      <nav aria-label="Main" className="flex gap-1 overflow-x-auto px-3 pb-3 md:flex-col">
        {/* The address of some pages is only known once they are opened. */}
        <Suspense fallback={<PageLinks pathname={null} />}>
          <CurrentPageLinks />
        </Suspense>
      </nav>
      <div className="absolute top-4 right-3 md:static md:mt-auto md:p-3">
        <ThemeToggle />
      </div>
    </aside>
  );
}
