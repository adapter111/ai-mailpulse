"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { Suspense } from "react";

import { ThemeToggle } from "@/components/layout/theme-toggle";
import { cn } from "@/lib/utils";

const pages = [
  { label: "Dashboard", href: "/" },
  { label: "Imports", href: "/imports" },
  { label: "Email", href: "/email" },
  { label: "Requests", href: "/requests" },
  { label: "Reports", href: "/reports" },
  { label: "Actions", href: "/actions" },
  { label: "Learning", href: "/learning" },
  { label: "Log", href: "/audit" },
  { label: "Bin", href: "/bin" },
];

function PageLinks({ pathname }: { pathname: string | null }) {
  return pages.map(({ label, href }) => {
    const current = href === "/" ? pathname === href : pathname?.startsWith(href);
    return (
      <Link
        key={href}
        href={href}
        aria-current={current ? "page" : undefined}
        className={cn(
          "rounded-full px-2.5 py-2 sm:px-3.5 text-[0.9375rem] text-muted-foreground outline-none transition-colors hover:text-foreground focus-visible:ring-2 focus-visible:ring-ring",
          current && "bg-muted text-foreground",
        )}
      >
        {label}
      </Link>
    );
  });
}

function CurrentPageLinks() {
  return <PageLinks pathname={usePathname()} />;
}

/** The app's name and the links to all pages, at the top of every page. */
export function SiteHeader() {
  return (
    <header className="mx-auto flex w-full max-w-[88rem] flex-wrap items-center gap-x-4 gap-y-2 px-4 py-4 md:px-8">
      <Link
        href="/"
        className="mr-auto py-1 font-heading text-xl font-medium tracking-tight outline-none focus-visible:underline"
      >
        Ops Assistant
      </Link>
      {/* On small screens, the links get lines of their own below the name. */}
      <nav
        aria-label="Main"
        className="-mx-1 flex flex-wrap gap-0.5 max-lg:order-last max-lg:w-full"
      >
        {/* The address of some pages is only known once they are opened. */}
        <Suspense fallback={<PageLinks pathname={null} />}>
          <CurrentPageLinks />
        </Suspense>
      </nav>
      <ThemeToggle />
    </header>
  );
}
