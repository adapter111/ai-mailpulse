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

const tabs: [string, string][] = [["all", "All"], ...Object.entries(approvalLabels)];

async function Actions({ searchParams }: Pick<PageProps<"/actions">, "searchParams">) {
  const { status } = await searchParams;
  const current =
    typeof status === "string" && Object.hasOwn(approvalLabels, status) ? status : "all";
  const actions = await getActions(current === "all" ? null : (current as ApprovalStatus));

  return (
    <>
      <div>
        <TabLinks
          label="Filter actions"
          tabs={tabs.map(([value, label]) => ({
            href: value === "all" ? "/actions" : `/actions?status=${value}`,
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
