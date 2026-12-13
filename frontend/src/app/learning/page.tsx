import type { Metadata } from "next";
import { Suspense } from "react";

import { PageHeader } from "@/components/layout/page-header";
import { Accuracy } from "@/components/learning/accuracy";
import { Corrections } from "@/components/learning/corrections";
import { Skeleton } from "@/components/ui/skeleton";
import { getLearning } from "@/lib/api";

export const metadata: Metadata = { title: "Learning" };

const description =
  "When you correct the AI, it gets your correction as an example, so it makes the same mistake less often.";

async function Learning() {
  const data = await getLearning();
  if (!data) {
    return (
      <div role="alert">
        <PageHeader
          title="Learning"
          description="This page couldn't be loaded. Check that the backend is running, then reload this page."
        />
      </div>
    );
  }
  const { percent, reviewed } = data.overall;
  return (
    <>
      <PageHeader
        title={percent === null ? "Learning" : `People agree with the AI ${percent}% of the time`}
        description={description}
      />
      {reviewed === 0 ? (
        <p className="panel gutter py-10">
          Nothing to measure yet. Accept, correct or reject some AI results on the Requests page.
        </p>
      ) : (
        <Accuracy data={data} />
      )}
      <Corrections data={data} />
    </>
  );
}

export default function LearningPage() {
  return (
    <Suspense fallback={<Skeleton className="mt-14 h-96" aria-hidden />}>
      <Learning />
    </Suspense>
  );
}
