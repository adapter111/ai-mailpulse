import type { Metadata } from "next";
import { Suspense } from "react";

import { PageHeader } from "@/components/layout/page-header";
import { ActionCard } from "@/components/actions/action-card";
import { TabLinks } from "@/components/tab-links";
import { Skeleton } from "@/components/ui/skeleton";
import { getActions } from "@/lib/api";
import { approvalLabels } from "@/lib/labels";
import type { ApprovalStatus } from "@/types/api";

export const metadata: Metadata = { title: "Actions" };

// Waiting comes first, because those are the actions that need a decision.
const tabs: [string, string][] = [...Object.entries(approvalLabels), ["all", "All"]];

async function Actions({ searchParams }: Pick<PageProps<"/actions">, "searchParams">) {
  const { status } = await searchParams;
  const current =
    tabs.map(([value]) => value).find((value) => value === status) ?? "pending";
  const actions = await getActions(current === "all" ? null : (current as ApprovalStatus));

  return (
    <>
      <div>
        <TabLinks
          label="Filter actions"
          tabs={tabs.map(([value, label]) => ({
            href: value === "pending" ? "/actions" : `/actions?status=${value}`,
            label,
            current: value === current,
          }))}
        />
      </div>
      {!actions ? (
        <p role="alert" className="panel gutter py-10">
          The actions couldn&apos;t be loaded. Check that the backend is running, then reload this
          page.
        </p>
      ) : actions.length === 0 ? (
        <p className="panel gutter py-10">
          {current === "all"
            ? "No actions yet. They are suggested when you create a report."
            : current === "pending"
              ? "Nothing is waiting for a decision. New actions are suggested when you create a report."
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
    <>
      <PageHeader
        title="Actions"
        description="Tasks suggested by AI reports. Nothing happens automatically; you decide."
      />
      <Suspense fallback={<Skeleton className="h-96" aria-hidden />}>
        <Actions searchParams={searchParams} />
      </Suspense>
    </>
  );
}
