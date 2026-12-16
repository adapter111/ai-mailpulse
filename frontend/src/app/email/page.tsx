import type { Metadata } from "next";
import { Suspense } from "react";

import { MailboxForm } from "@/components/email/mailbox-form";
import { PageHeader } from "@/components/layout/page-header";
import { Skeleton } from "@/components/ui/skeleton";
import { getMailbox } from "@/lib/api";

export const metadata: Metadata = { title: "Email" };

const description =
  "Emails whose subject starts with the prefix become requests. The app only reads the inbox: it never marks, moves or deletes an email.";

async function Mailbox() {
  const mailbox = await getMailbox();
  if (!mailbox) {
    return (
      <p role="alert" className="panel gutter py-10">
        The settings couldn&apos;t be loaded. Check that the backend is running,
        then reload this page.
      </p>
    );
  }
  return <MailboxForm initial={mailbox} />;
}

export default function EmailPage() {
  return (
    <>
      <PageHeader title="Email" description={description} />
      <Suspense fallback={<Skeleton className="h-96" aria-hidden />}>
        <Mailbox />
      </Suspense>
    </>
  );
}
