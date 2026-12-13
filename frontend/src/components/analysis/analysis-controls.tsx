"use client";

import { CircleAlert } from "lucide-react";
import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";

import { Alert, AlertDescription } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import { NativeSelect, NativeSelectOption } from "@/components/ui/native-select";
import { fetchAnalysis, startAnalysis, stopAnalysis } from "@/lib/analysis-client";
import type { AnalysisOverview } from "@/types/api";

const POLL_MS = 2_000;
const AMOUNTS = [10, 50, 100];

export function AnalysisControls({ initial }: { initial: AnalysisOverview }) {
  const router = useRouter();
  const [overview, setOverview] = useState(initial);
  // This component stays alive while other pages are open, so take over newer server data.
  const [lastInitial, setLastInitial] = useState(initial);
  if (initial !== lastInitial) {
    setLastInitial(initial);
    setOverview(initial);
  }
  const [amount, setAmount] = useState("10");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const { job } = overview;
  const running = job?.running ?? false;
  const remaining = overview.pending + overview.failed;

  useEffect(() => {
    if (!running) return;
    let active = true;
    let timer: ReturnType<typeof setTimeout>;
    async function poll() {
      try {
        const next = await fetchAnalysis();
        if (!active) return;
        setError(null);
        setOverview(next);
        // The totals above come from the server, so refresh them when the run ends.
        if (!next.job?.running) return router.refresh();
      } catch (cause) {
        if (!active) return;
        setError((cause as Error).message);
      }
      timer = setTimeout(poll, POLL_MS);
    }
    timer = setTimeout(poll, POLL_MS);
    return () => {
      active = false;
      clearTimeout(timer);
    };
  }, [running, router]);

  async function run(action: () => Promise<AnalysisOverview>) {
    setError(null);
    setBusy(true);
    try {
      setOverview(await action());
    } catch (cause) {
      setError((cause as Error).message);
    } finally {
      setBusy(false);
    }
  }

  const processed = job ? job.completed + job.failed : 0;
  const problem = error ?? (running ? null : job?.message);

  return (
    <section aria-label="AI analysis" className="panel gutter flex flex-col gap-4 py-5">
      <div className="flex flex-wrap items-center justify-between gap-x-8 gap-y-4">
        <div>
          <h2 className="inline font-medium">AI analysis: </h2>
          <p className="inline text-muted-foreground">
            {remaining === 0 && overview.completed > 0
              ? "every request has been analyzed"
              : `${overview.completed} analyzed, ${overview.pending} waiting`}
            {overview.failed > 0 && `, ${overview.failed} failed`}.
            {remaining > 0 &&
              (overview.configured
                ? ` Messages are sent to Google Gemini (${overview.model}).`
                : " Add your Gemini key to .env and restart the backend to start analyzing.")}
          </p>
        </div>
        {running ? (
          <Button variant="outline" disabled={busy} onClick={() => run(stopAnalysis)}>
            Stop
          </Button>
        ) : (
          overview.configured &&
          remaining > 0 && (
            <div className="flex flex-wrap items-center gap-3">
              <NativeSelect
                aria-label="How many requests to analyze"
                value={amount}
                onChange={(event) => setAmount(event.target.value)}
              >
                {AMOUNTS.map((value) => (
                  <NativeSelectOption key={value} value={value}>
                    Up to {value} requests
                  </NativeSelectOption>
                ))}
                <NativeSelectOption value="all">All {remaining} remaining</NativeSelectOption>
              </NativeSelect>
              <Button
                disabled={busy}
                onClick={() => run(() => startAnalysis(amount === "all" ? null : Number(amount)))}
              >
                Analyze
              </Button>
            </div>
          )
        )}
      </div>
      {running && job && (
        <div className="flex items-center gap-4">
          <progress
            className="h-2 min-w-0 flex-1 appearance-none overflow-hidden rounded-full bg-muted [&::-moz-progress-bar]:bg-brand [&::-webkit-progress-bar]:bg-muted [&::-webkit-progress-value]:rounded-full [&::-webkit-progress-value]:bg-brand [&::-webkit-progress-value]:transition-all"
            aria-label="Analysis progress"
            value={processed}
            max={job.total}
          />
          <span>
            {processed} of {job.total}
          </span>
        </div>
      )}
      {problem && (
        <Alert variant={error ? "destructive" : "default"}>
          <CircleAlert aria-hidden />
          <AlertDescription>{problem}</AlertDescription>
        </Alert>
      )}
    </section>
  );
}
