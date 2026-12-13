import { DeleteButton } from "@/components/bin/delete-button";
import { PriorityBadge, ReviewBadge } from "@/components/requests/badges";
import { Note } from "@/components/requests/note";
import { NoteForm } from "@/components/requests/note-form";
import { ReviewControls } from "@/components/requests/review-controls";
import { ValueSelect } from "@/components/requests/value-select";
import {
  Card,
  CardAction,
  CardContent,
  CardDescription,
  CardFooter,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { describeEntry } from "@/lib/audit";
import {
  categoryLabels,
  formatCreatedAt,
  formatSentAt,
  languageLabel,
  reviewLabels,
  sentimentLabels,
} from "@/lib/labels";
import type { Analysis, RequestDetail } from "@/types/api";

function Field({ label, children }: { label: string; children: React.ReactNode }) {
  return (
    <div className="grid gap-x-4 sm:grid-cols-[9rem_1fr]">
      <dt className="text-muted-foreground">{label}</dt>
      <dd className="break-words">{children}</dd>
    </div>
  );
}

function AnalysisFields({ analysis }: { analysis: Analysis }) {
  return (
    <dl className="flex max-w-3xl flex-col gap-3">
      <Field label="Category">{categoryLabels[analysis.category]}</Field>
      <Field label="Priority">
        <PriorityBadge priority={analysis.priority} />
      </Field>
      <Field label="Sentiment">{sentimentLabels[analysis.sentiment]}</Field>
      <Field label="Confidence">
        <span className="capitalize">{analysis.confidence_level}</span>
      </Field>
      <Field label="Next step">{analysis.suggested_action}</Field>
      <Field label="Why">{analysis.reasoning}</Field>
    </dl>
  );
}

/** Everything about one request. Shown on its own page, and beside the list of requests. */
export function RequestDetails({
  request,
  heading: Heading = "h1",
  afterDelete = "/requests",
}: {
  request: RequestDetail;
  heading?: "h1" | "h2";
  /** Where to go when the request was deleted. */
  afterDelete?: string;
}) {
  const { analysis, earlier_analyses: earlier, notes, history } = request;
  const name = request.external_id ?? `Request ${request.id}`;

  return (
    <article className="panel divide-y motion-safe:animate-in motion-safe:fade-in">
      <header className="gutter flex flex-col gap-5 py-7">
        <div className="flex items-center justify-between gap-3">
          <span className="break-all text-muted-foreground">{name}</span>
          <DeleteButton kind="request" id={request.id} name={name} redirectTo={afterDelete} />
        </div>
        <Heading className="max-w-3xl font-heading text-3xl leading-tight tracking-tight text-pretty break-words">
          {analysis?.summary ?? "Not analyzed yet"}
        </Heading>
        <blockquote
          lang={analysis?.language ?? undefined}
          className="max-w-3xl text-lg break-words whitespace-pre-wrap"
        >
          {request.customer_message}
        </blockquote>
        {analysis?.translation && (
          <div className="flex max-w-3xl flex-col gap-1">
            <h3 className="text-sm">English translation by the AI</h3>
            <p className="text-lg break-words whitespace-pre-wrap">{analysis.translation}</p>
          </div>
        )}
        <p className="text-sm text-muted-foreground">
          Sent: {formatSentAt(request.submitted_at)}. Imported from {request.filename}.
          {analysis?.language && ` Language: ${languageLabel(analysis.language)}.`}
        </p>
        <div className="flex flex-wrap gap-x-6 gap-y-4">
          <ValueSelect id={request.id} field="status" value={request.status} />
          <ValueSelect id={request.id} field="category" value={request.category} />
          <ValueSelect id={request.id} field="priority" value={request.priority} />
        </div>
      </header>

      <Card className="rounded-none bg-transparent">
        <CardHeader>
          <CardTitle>AI suggestion</CardTitle>
          {analysis && (
            <CardDescription>
              By {analysis.model_name}, {formatCreatedAt(analysis.created_at)}
              {analysis.example_count > 0 &&
                `, with ${analysis.example_count} of your corrections as ${analysis.example_count === 1 ? "an example" : "examples"}`}
              . Accept it, or choose another category or priority above.
            </CardDescription>
          )}
          {analysis?.requires_human_review && analysis.review_status === "pending" && (
            <CardAction>
              <ReviewBadge />
            </CardAction>
          )}
        </CardHeader>
        <CardContent>
          {analysis ? (
            <AnalysisFields analysis={analysis} />
          ) : (
            <p>
              {request.analysis_status === "failed"
                ? "The AI gave no valid answer for this message. You can try again."
                : "Not analyzed yet."}
            </p>
          )}
          {earlier.length > 0 && (
            <details className="mt-6">
              <summary className="cursor-pointer underline underline-offset-4">
                Earlier results ({earlier.length})
              </summary>
              <ul className="mt-4 flex flex-col gap-6">
                {earlier.map((item) => (
                  <li key={item.id} className="flex flex-col gap-3 border-l pl-5">
                    <p>
                      {item.model_name}, {formatCreatedAt(item.created_at)}.{" "}
                      {reviewLabels[item.review_status]}.
                    </p>
                    <AnalysisFields analysis={item} />
                  </li>
                ))}
              </ul>
            </details>
          )}
        </CardContent>
        <CardFooter>
          <ReviewControls id={request.id} analysis={analysis} />
        </CardFooter>
      </Card>

      <Card className="rounded-none bg-transparent">
        <CardHeader>
          <CardTitle>Notes</CardTitle>
          <CardDescription>Only for your team. Notes aren&apos;t sent to the AI.</CardDescription>
        </CardHeader>
        <CardContent className="flex flex-col gap-5">
          <NoteForm id={request.id} />
          {notes.length > 0 && (
            <ul className="flex flex-col gap-4">
              {notes.map((note) => (
                <li key={note.id}>
                  <Note requestId={request.id} note={note} />
                </li>
              ))}
            </ul>
          )}
        </CardContent>
      </Card>

      <Card className="rounded-none bg-transparent">
        <CardHeader>
          <CardTitle>History</CardTitle>
        </CardHeader>
        <CardContent>
          {history.length > 0 ? (
            <ol className="flex flex-col gap-2">
              {history.map((entry) => (
                <li key={entry.id} className="flex flex-col sm:flex-row sm:gap-4">
                  <span className="w-44 shrink-0 text-sm leading-6 text-muted-foreground">
                    {formatCreatedAt(entry.created_at)}
                  </span>
                  {describeEntry(entry)}
                </li>
              ))}
            </ol>
          ) : (
            <p>No changes yet.</p>
          )}
        </CardContent>
      </Card>
    </article>
  );
}
