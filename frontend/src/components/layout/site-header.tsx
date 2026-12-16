"use client";

import { Menu } from "@base-ui/react/menu";
import { ChevronDown } from "lucide-react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { Suspense } from "react";

import { ThemeToggle } from "@/components/layout/theme-toggle";
import { cn } from "@/lib/utils";

const pages = [
  { label: "Dashboard", href: "/" },
  { label: "Email", href: "/email" },
  { label: "Requests", href: "/requests" },
  { label: "Reports", href: "/reports" },
  { label: "Actions", href: "/actions" },
];

/** Pages used less often, behind the "More" button. */
const morePages = [
  { label: "Imports", href: "/imports" },
  { label: "Learning", href: "/learning" },
  { label: "Log", href: "/audit" },
  { label: "Bin", href: "/bin" },
];

const isCurrent = (href: string, pathname: string | null) =>
  href === "/" ? pathname === href : Boolean(pathname?.startsWith(href));

const linkClass =
  "rounded-full px-2.5 py-2 sm:px-3.5 text-[0.9375rem] text-muted-foreground outline-none transition-colors hover:text-foreground focus-visible:ring-2 focus-visible:ring-ring";

function MoreMenu({ pathname }: { pathname: string | null }) {
  const current = morePages.find(({ href }) => isCurrent(href, pathname));
  return (
    <Menu.Root>
      <Menu.Trigger
        className={cn(
          linkClass,
          "inline-flex items-center gap-1 data-popup-open:text-foreground",
          current && "bg-muted text-foreground",
        )}
      >
        {/* Shows which of its pages is open. */}
        {current?.label ?? "More"}
        <ChevronDown aria-hidden className="size-4" />
      </Menu.Trigger>
      <Menu.Portal>
        <Menu.Positioner
          className="z-50 outline-none"
          sideOffset={6}
          align="end"
        >
          <Menu.Popup className="min-w-40 origin-[var(--transform-origin)] rounded-2xl bg-popover p-1.5 text-popover-foreground shadow-xl outline-none transition-[opacity,scale] duration-150 data-ending-style:scale-97 data-ending-style:opacity-0 data-starting-style:scale-97 data-starting-style:opacity-0">
            {morePages.map(({ label, href }) => (
              <Menu.LinkItem
                key={href}
                closeOnClick
                aria-current={isCurrent(href, pathname) ? "page" : undefined}
                className="block rounded-xl px-3.5 py-2 text-[0.9375rem] text-muted-foreground outline-none data-highlighted:bg-muted data-highlighted:text-foreground aria-[current=page]:text-foreground"
                render={<Link href={href} />}
              >
                {label}
              </Menu.LinkItem>
            ))}
          </Menu.Popup>
        </Menu.Positioner>
      </Menu.Portal>
    </Menu.Root>
  );
}

function PageLinks({ pathname }: { pathname: string | null }) {
  return (
    <>
      {pages.map(({ label, href }) => {
        const current = isCurrent(href, pathname);
        return (
          <Link
            key={href}
            href={href}
            aria-current={current ? "page" : undefined}
            className={cn(linkClass, current && "bg-muted text-foreground")}
          >
            {label}
          </Link>
        );
      })}
      <MoreMenu pathname={pathname} />
    </>
  );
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
