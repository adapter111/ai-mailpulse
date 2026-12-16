"use client";

import { CircleAlert } from "lucide-react";
import { useRouter } from "next/navigation";
import { useState } from "react";

import { Alert, AlertDescription } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { formatCreatedAt } from "@/lib/labels";
import { checkMailbox, saveMailbox } from "@/lib/mailbox-client";
import type { MailCheckResult, Mailbox, MailboxUpdate } from "@/types/api";

const toForm = (mailbox: Mailbox): MailboxUpdate => ({
  address: mailbox.address ?? "",
  server: mailbox.server ?? "",
  subject_prefix: mailbox.subject_prefix,
  check_automatically: mailbox.check_automatically,
  check_interval_minutes: mailbox.check_interval_minutes,
  analyze_automatically: mailbox.analyze_automatically,
});

function describeCheck(result: MailCheckResult): string {
  const { imported, duplicates, skipped } = result;
  const parts = [
    imported === 0
      ? "No new emails"
      : imported === 1
        ? "1 email imported"
        : `${imported} emails imported`,
    duplicates > 0 && `${duplicates} already imported`,
    skipped > 0 && `${skipped} empty, skipped`,
  ].filter(Boolean);
  let text = `${parts.join(", ")}.`;
  if (result.analysis_started) text += " The AI is analyzing them now.";
  if (result.more) text += " More are waiting and come with the next check.";
  return text;
}

function Field({
  label,
  hint,
  children,
}: {
  label: string;
  hint?: string;
  children: React.ReactNode;
}) {
  return (
    <label className="flex flex-col gap-1.5">
      <span>{label}</span>
      {children}
      {hint && <span className="text-sm text-muted-foreground">{hint}</span>}
    </label>
  );
}

/** The address that is checked for emails, how, and a button to check now. */
export function MailboxForm({ initial }: { initial: Mailbox }) {
  const router = useRouter();
  const [mailbox, setMailbox] = useState(initial);
  const [form, setForm] = useState(() => toForm(initial));
  // This component stays alive while other pages are open, so take over newer server data.
  const [lastInitial, setLastInitial] = useState(initial);
  if (initial !== lastInitial) {
    setLastInitial(initial);
    setMailbox(initial);
    setForm(toForm(initial));
  }
  const [busy, setBusy] = useState<"save" | "check" | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [message, setMessage] = useState<string | null>(null);

  const change = <K extends keyof MailboxUpdate>(
    field: K,
    value: MailboxUpdate[K],
  ) => setForm((current) => ({ ...current, [field]: value }));

  async function run(kind: "save" | "check", action: () => Promise<string>) {
    setBusy(kind);
    setError(null);
    setMessage(null);
    try {
      setMessage(await action());
      router.refresh();
    } catch (cause) {
      setError((cause as Error).message);
      if (kind === "check") router.refresh();
    } finally {
      setBusy(null);
    }
  }

  const save = () =>
    run("save", async () => {
      const saved = await saveMailbox(form);
      setMailbox(saved);
      setForm(toForm(saved));
      return "Saved.";
    });

  const check = () =>
    run("check", async () => {
      const result = await checkMailbox();
      setMailbox(result.mailbox);
      return describeCheck(result);
    });

  const changed = JSON.stringify(form) !== JSON.stringify(toForm(mailbox));
  const ready = Boolean(mailbox.address) && mailbox.password_set && !changed;
  const problem = error ?? (busy || message ? null : mailbox.last_error);

  return (
    <div className="flex flex-col gap-6">
      <form
        aria-label="Mailbox"
        className="panel gutter flex flex-col gap-6 py-7"
        onSubmit={(event) => {
          event.preventDefault();
          void save();
        }}
      >
        <div className="grid gap-5 md:grid-cols-3">
          <Field label="Email address">
            <Input
              type="email"
              autoComplete="off"
              placeholder="ops@example.com"
              value={form.address ?? ""}
              onChange={(event) => change("address", event.target.value)}
            />
          </Field>
          <Field
            label="Mail server"
            hint="Leave empty to use the suggested one."
          >
            <Input
              autoComplete="off"
              placeholder={mailbox.suggested_server ?? "imap.example.com"}
              value={form.server ?? ""}
              onChange={(event) => change("server", event.target.value)}
            />
          </Field>
          <Field
            label="Subject starts with"
            hint="Other emails are left alone."
          >
            <Input
              required
              maxLength={50}
              value={form.subject_prefix}
              onChange={(event) => change("subject_prefix", event.target.value)}
            />
          </Field>
        </div>

        <div className="flex flex-col gap-3">
          <label className="flex w-fit cursor-pointer flex-wrap items-center gap-3">
            <input
              type="checkbox"
              className="size-4 accent-brand"
              checked={form.check_automatically}
              onChange={(event) =>
                change("check_automatically", event.target.checked)
              }
            />
            Check automatically every
            <Input
              type="number"
              aria-label="Minutes between checks"
              className="h-9 w-20"
              min={1}
              max={1440}
              value={form.check_interval_minutes}
              onChange={(event) =>
                change("check_interval_minutes", Number(event.target.value))
              }
            />
            minutes
          </label>
          <div>
            <label className="flex w-fit cursor-pointer items-center gap-3">
              <input
                type="checkbox"
                className="size-4 accent-brand"
                checked={form.analyze_automatically}
                onChange={(event) =>
                  change("analyze_automatically", event.target.checked)
                }
              />
              Analyze new emails with the AI right away
            </label>
            <p className="pl-7 text-sm text-muted-foreground">
              {mailbox.gemini_configured
                ? "Their subject and text go to Gemini. The sender's address doesn't."
                : "No Gemini key is set, so emails wait until you analyze them on the Requests page."}
            </p>
          </div>
        </div>

        <div>
          <Button type="submit" disabled={busy !== null || !changed}>
            {busy === "save" ? "Saving…" : "Save"}
          </Button>
        </div>
      </form>

      <section
        aria-label="Checking"
        className="panel gutter flex flex-col gap-4 py-7"
      >
        <div className="flex flex-wrap items-center justify-between gap-x-8 gap-y-4">
          <p className="text-muted-foreground">
            {!mailbox.password_set
              ? "Add MAILBOX_PASSWORD to .env in the project folder, then restart the backend."
              : mailbox.last_checked_at
                ? `Last checked ${formatCreatedAt(mailbox.last_checked_at)}.`
                : "Not checked yet."}
          </p>
          <Button
            variant="outline"
            disabled={busy !== null || !ready}
            onClick={() => void check()}
          >
            {busy === "check" ? "Checking…" : "Check now"}
          </Button>
        </div>
        <p role="status" className={message ? undefined : "sr-only"}>
          {message}
        </p>
        {problem && (
          <Alert variant="destructive">
            <CircleAlert aria-hidden />
            <AlertDescription>{problem}</AlertDescription>
          </Alert>
        )}
      </section>
    </div>
  );
}
