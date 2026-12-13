import { categoryLabels } from "@/lib/labels";
import type { Agreement, LearningOverview } from "@/types/api";

// With fewer reviews, one more can change the result a lot.
const ENOUGH_REVIEWS = 20;

const results = (count: number) =>
  `${count.toLocaleString("en")} ${count === 1 ? "result" : "results"}`;

/** Where the AI is weak, and whether the examples help. */
export function Accuracy({ data }: { data: LearningOverview }) {
  const { overall, by_category: categories } = data;
  const changes = [
    ["category changed", data.category_changes],
    ["priority changed", data.priority_changes],
    // Only results from before rejecting was removed.
    ...(data.rejected > 0 ? [["rejected", data.rejected] as const] : []),
  ] as const;

  return (
    <div className="grid gap-4 lg:grid-cols-2">
      <section aria-label="By category" className="panel gutter flex min-w-0 flex-col gap-6 py-7">
        <h2 className="text-lg font-medium">How often the category is right</h2>
        {categories.length === 0 ? (
          <p>Every reviewed result was rejected, so the right categories aren&apos;t known.</p>
        ) : (
          <ul className="flex flex-col">
            {categories.map(({ category, percent, agreed, reviewed }, index) => (
              <li
                key={category}
                className="grid grid-cols-[8.5rem_1fr_5.5rem] items-center gap-3 py-2.5 sm:grid-cols-[10rem_1fr_7rem]"
              >
                <span>{categoryLabels[category]}</span>
                <span className="h-3 overflow-hidden rounded-full bg-muted" aria-hidden>
                  <span
                    // The weakest category comes first.
                    className={`block h-full origin-left rounded-full motion-safe:animate-grow-x ${index === 0 && agreed < reviewed ? "bg-brand" : "bg-foreground/35"}`}
                    style={{ width: `${percent}%` }}
                  />
                </span>
                <span className="text-right">
                  {percent}%{" "}
                  <span className="text-sm text-muted-foreground">
                    <span className="sr-only">, </span>
                    {agreed} of {reviewed}
                  </span>
                </span>
              </li>
            ))}
          </ul>
        )}
      </section>

      <section aria-label="Reviews" className="panel gutter flex min-w-0 flex-col gap-6 py-7">
        <h2 className="text-lg font-medium">What people decided</h2>
        <dl className="flex flex-wrap gap-x-10 gap-y-5">
          {changes.map(([label, count]) => (
            <div key={label} className="flex flex-col-reverse">
              <dt className="text-muted-foreground">{label}</dt>
              <dd className="font-heading text-4xl tracking-tight">{count.toLocaleString("en")}</dd>
            </div>
          ))}
        </dl>
        <dl className="flex flex-col gap-2 border-t pt-5">
          <Comparison label="Without examples" agreement={data.without_examples} />
          <Comparison label="With examples" agreement={data.with_examples} />
        </dl>
        <p className="text-sm text-muted-foreground">
          Based on the {results(overall.reviewed)} that people reviewed.
          {overall.reviewed < ENOUGH_REVIEWS &&
            " That is few, so the percentages can still change a lot."}
        </p>
      </section>
    </div>
  );
}

function Comparison({ label, agreement }: { label: string; agreement: Agreement }) {
  return (
    <div className="flex flex-wrap justify-between gap-x-6">
      <dt>{label}</dt>
      <dd>
        {agreement.percent === null ? (
          <span className="text-muted-foreground">No reviews yet</span>
        ) : (
          <>
            {agreement.percent}% right{" "}
            <span className="text-sm text-muted-foreground">
              ({agreement.agreed} of {agreement.reviewed})
            </span>
          </>
        )}
      </dd>
    </div>
  );
}
