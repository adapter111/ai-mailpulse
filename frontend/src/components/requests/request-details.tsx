import { PriorityBadge, ReviewBadge } from "@/components/requests/badges";
import { StatusSelect } from "@/components/requests/status-select";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { categoryLabels, formatSentAt, sentimentLabels } from "@/lib/labels";
import type { RequestDetail } from "@/types/api";

function Field({ label, children }: { label: string; children: React.ReactNode }) {
  return (
    <div className="flex flex-col gap-1">
      <dt className="text-xs text-muted-foreground">{label}</dt>
      <dd>{children}</dd>
    </div>
  );
}

export function RequestDetails({ request }: { request: RequestDetail }) {
  const { analysis } = request;

  return (
    <>
      <header className="flex flex-wrap items-center justify-between gap-3">
        <h1 className="text-2xl font-semibold tracking-tight break-all">
          {request.external_id ?? `Request ${request.id}`}
        </h1>
        <StatusSelect id={request.id} status={request.status} />
      </header>

      <Card>
        <CardHeader>
          <CardTitle>Customer message</CardTitle>
          <CardDescription>
            Sent: {formatSentAt(request.submitted_at)}. Imported from {request.filename}.
          </CardDescription>
        </CardHeader>
        <CardContent className="text-base break-words whitespace-pre-wrap">
          {request.customer_message}
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle>AI analysis</CardTitle>
          {analysis && (
            <CardDescription>
              By {analysis.model_name}. Check it before acting on it.
            </CardDescription>
          )}
        </CardHeader>
        <CardContent>
          {analysis ? (
            <dl className="grid gap-5 sm:grid-cols-4">
              <Field label="Category">
                {request.category ? categoryLabels[request.category] : "–"}
              </Field>
              <Field label="Priority">
                <PriorityBadge priority={request.priority} />
              </Field>
              <Field label="Sentiment">{sentimentLabels[analysis.sentiment]}</Field>
              <Field label="Confidence">
                <span className="capitalize">{analysis.confidence_level}</span>
              </Field>
              <div className="flex flex-col gap-5 sm:col-span-4">
                <Field label="Summary">{analysis.summary}</Field>
                <Field label="Suggested action">{analysis.suggested_action}</Field>
                <Field label="Why">{analysis.reasoning}</Field>
                {analysis.requires_human_review && analysis.review_status === "pending" && (
                  <Field label="Review">
                    <ReviewBadge />
                  </Field>
                )}
              </div>
            </dl>
          ) : (
            <p className="text-sm text-muted-foreground">
              {request.analysis_status === "failed"
                ? "The AI gave no valid answer for this message. Run the analysis again from the dashboard."
                : "Not analyzed yet. You can start an analysis from the dashboard."}
            </p>
          )}
        </CardContent>
      </Card>
    </>
  );
}
