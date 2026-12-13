import type { Metadata } from "next";
import Link from "next/link";

import { PageHeader } from "@/components/layout/page-header";
import { buttonVariants } from "@/components/ui/button";

export const metadata: Metadata = { title: "Not found" };

export default function NotFound() {
  return (
    <PageHeader
      title="This page doesn't exist"
      description="The address may be wrong, or the record may have been deleted."
    >
      <Link href="/" className={buttonVariants()}>
        Go to the dashboard
      </Link>
    </PageHeader>
  );
}
