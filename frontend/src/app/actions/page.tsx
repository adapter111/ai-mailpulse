import type { Metadata } from "next";
import Link from "next/link";
import { Suspense } from "react";

import { ActionCard } from "@/components/actions/action-card";
import { buttonVariants } from "@/components/ui/button";
import { Skeleton } from "@/components/ui/skeleton";
import { getActions } from "@/lib/api";
import { approvalLabels } from "@/lib/labels";
import type { ApprovalStatus } from "@/types/api";

export const metadata: Metadata = { title: "Action Center · AI Business Operations Assistant" };

const tabs: [string, string][] = [["all", "All"], ...Object.entries(approvalLabels)];

async function Actions({ searchParams }: Pick<PageProps<"/actions">, "searchParams">) {
  const { status } = await searchParams;
  const current = typeof status === "string" && Object.hasOwn(approvalLabels, status) ? status : "all";
  const actions = await getActions(current === "all" ? null : (current as ApprovalStatus));

  return (
    <>
      <nav aria-label="Filter actions" className="flex flex-wrap gap-2">
        {tabs.map(([value, label]) => (
          <Link
            key={value}
            href={value === "all" ? "/actions" : `/actions?status=${value}`}
            aria-current={value === current ? "page" : undefined}
            className={buttonVariants({ variant: value === current ? "secondary" : "ghost" })}
          >
            {label}
          </Link>
        ))}
      </nav>
      {!actions ? (
        <p role="alert" className="text-sm text-muted-foreground">
          The actions couldn&apos;t be loaded. Check that the backend is running, then reload this
          page.
        </p>
      ) : actions.length === 0 ? (
        <p className="rounded-xl border border-dashed px-6 py-12 text-center text-sm text-muted-foreground">
          {current === "all"
            ? "No actions yet. They are suggested when you create a report."
            : "No actions here."}
        </p>
      ) : (
        <ul className="flex flex-col gap-4">
          {actions.map((action) => (
            <li key={action.id}>
              <ActionCard action={action} />
            </li>
          ))}
        </ul>
      )}
    </>
  );
}

export default function ActionsPage({ searchParams }: PageProps<"/actions">) {
  return (
    <div className="mx-auto flex max-w-4xl flex-col gap-6">
      <header>
        <h1 className="text-2xl font-semibold tracking-tight">Action Center</h1>
        <p className="text-sm text-muted-foreground">
          Tasks suggested by AI reports. Nothing happens automatically; you decide.
        </p>
      </header>
      <Suspense fallback={<Skeleton className="h-96 rounded-xl" aria-hidden />}>
        <Actions searchParams={searchParams} />
      </Suspense>
    </div>
  );
}
