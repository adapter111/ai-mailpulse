import Link from "next/link";

import { SettingCheckbox } from "@/components/learning/setting-checkbox";
import { categoryLabels, priorityLabels } from "@/lib/labels";
import type { Correction, LearningOverview } from "@/types/api";

/** Says what a person changed, such as "Category: Delivery → Refund". */
function Change({ label, from, to }: { label: string; from: string; to: string }) {
  if (from === to) return null;
  return (
    <span>
      <span className="text-muted-foreground">{label}:</span> {from}
      <span aria-label="to"> → </span>
      {to}
    </span>
  );
}

function CorrectionRow({ item }: { item: Correction }) {
  return (
    <li className="flex flex-wrap items-start justify-between gap-x-8 gap-y-2 py-4">
      <div className="flex min-w-0 flex-1 basis-72 flex-col gap-1">
        <Link
          href={`/requests/${item.request_id}`}
          className="line-clamp-2 break-words underline-offset-4 hover:underline"
        >
          {item.summary}
        </Link>
        <span className="flex flex-wrap gap-x-5 text-sm">
          <Change
            label="Category"
            from={categoryLabels[item.ai_category]}
            to={categoryLabels[item.category]}
          />
          <Change
            label="Priority"
            from={priorityLabels[item.ai_priority]}
            to={priorityLabels[item.priority]}
          />
        </span>
      </div>
      <div className="flex flex-col gap-0.5 sm:w-40">
        <SettingCheckbox
          path={`/corrections/${item.request_id}`}
          field="use_as_example"
          checked={item.use_as_example}
          label="Use as example"
          description={`Use as example: ${item.summary}`}
        />
        {item.sent && <span className="text-sm text-muted-foreground">Sent to the AI</span>}
      </div>
    </li>
  );
}

/** The corrections the AI learns from. */
export function Corrections({ data }: { data: LearningOverview }) {
  const { corrections, total_corrections: total, example_limit: limit } = data;
  return (
    <section aria-label="Corrections" className="panel gutter flex flex-col gap-4 py-7">
      <div className="flex flex-wrap items-center justify-between gap-x-8 gap-y-3">
        <h2 className="text-lg font-medium">Your corrections</h2>
        <SettingCheckbox
          path=""
          field="enabled"
          checked={data.enabled}
          label="Let the AI learn from them"
        />
      </div>
      <p className="max-w-3xl text-muted-foreground">
        {data.enabled
          ? `The ${limit} newest ones you allow are sent to Google Gemini with each new analysis. Results you already have don't change.`
          : "Learning is off. The AI gets no examples."}
      </p>
      {corrections.length === 0 ? (
        <p>
          No corrections yet. Change the category or priority of an analyzed request to add one.
        </p>
      ) : (
        <ul className="divide-y border-t">
          {corrections.map((item) => (
            <CorrectionRow key={item.request_id} item={item} />
          ))}
        </ul>
      )}
      {total > corrections.length && (
        <p className="text-sm text-muted-foreground">
          Showing the newest {corrections.length} of {total.toLocaleString("en")}.
        </p>
      )}
    </section>
  );
}
