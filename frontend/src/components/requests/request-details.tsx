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
    <div className="flex flex-col gap-1">
      <dt className="text-xs text-muted-foreground">{label}</dt>
      <dd className="break-words">{children}</dd>
    </div>
  );
}

function AnalysisFields({ analysis }: { analysis: Analysis }) {
  return (
    <dl className="grid grid-cols-2 gap-5 sm:grid-cols-4">
      <Field label="Category">{categoryLabels[analysis.category]}</Field>
      <Field label="Priority">
        <PriorityBadge priority={analysis.priority} />
      </Field>
      <Field label="Sentiment">{sentimentLabels[analysis.sentiment]}</Field>
      <Field label="Confidence">
        <span className="capitalize">{analysis.confidence_level}</span>
      </Field>
      <div className="col-span-full flex flex-col gap-5">
        <Field label="Summary">{analysis.summary}</Field>
        <Field label="Suggested action">{analysis.suggested_action}</Field>
        <Field label="Why">{analysis.reasoning}</Field>
      </div>
    </dl>
  );
}

export function RequestDetails({ request }: { request: RequestDetail }) {
  const { analysis, earlier_analyses: earlier, notes, history } = request;
  const name = request.external_id ?? `Request ${request.id}`;

  return (
    <>
      <header className="flex flex-col gap-3">
        <div className="flex items-start justify-between gap-3">
          <h1 className="text-2xl font-semibold tracking-tight break-all">{name}</h1>
          <DeleteButton kind="request" id={request.id} name={name} redirectTo="/requests" />
        </div>
        <div className="flex flex-wrap gap-x-6 gap-y-2">
          <ValueSelect id={request.id} field="status" value={request.status} />
          <ValueSelect id={request.id} field="category" value={request.category} />
          <ValueSelect id={request.id} field="priority" value={request.priority} />
        </div>
      </header>

      <Card>
        <CardHeader>
          <CardTitle>Customer message</CardTitle>
          <CardDescription>
            Sent: {formatSentAt(request.submitted_at)}. Imported from {request.filename}.
            {analysis?.language && ` Language: ${languageLabel(analysis.language)}.`}
          </CardDescription>
        </CardHeader>
        <CardContent className="flex flex-col gap-4">
          <p
            lang={analysis?.language ?? undefined}
            className="text-base break-words whitespace-pre-wrap"
          >
            {request.customer_message}
          </p>
          {analysis?.translation && (
            <div className="flex flex-col gap-1 border-t pt-4">
              <h2 className="text-xs text-muted-foreground">English translation by the AI</h2>
              <p className="text-base break-words whitespace-pre-wrap">{analysis.translation}</p>
            </div>
          )}
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle>AI suggestion</CardTitle>
          {analysis && (
            <CardDescription>
              By {analysis.model_name}, {formatCreatedAt(analysis.created_at)}. Accept it, or choose
              another category or priority above.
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
            <p className="text-muted-foreground">
              {request.analysis_status === "failed"
                ? "The AI gave no valid answer for this message. You can try again."
                : "Not analyzed yet."}
            </p>
          )}
          {earlier.length > 0 && (
            <details className="mt-5 border-t pt-4">
              <summary className="cursor-pointer">Earlier results ({earlier.length})</summary>
              <ul className="mt-4 flex flex-col gap-6">
                {earlier.map((item) => (
                  <li key={item.id} className="flex flex-col gap-3 border-l-2 pl-4">
                    <p className="text-muted-foreground">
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

      <Card>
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

      <Card>
        <CardHeader>
          <CardTitle>History</CardTitle>
        </CardHeader>
        <CardContent>
          {history.length > 0 ? (
            <ol className="flex flex-col gap-2">
              {history.map((entry) => (
                <li key={entry.id} className="flex flex-col sm:flex-row sm:gap-4">
                  <span className="w-44 shrink-0 text-muted-foreground tabular-nums">
                    {formatCreatedAt(entry.created_at)}
                  </span>
                  {describeEntry(entry)}
                </li>
              ))}
            </ol>
          ) : (
            <p className="text-muted-foreground">No changes yet.</p>
          )}
        </CardContent>
      </Card>
    </>
  );
}
