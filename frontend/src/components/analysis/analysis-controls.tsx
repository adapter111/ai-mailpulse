"use client";

import { CircleAlert } from "lucide-react";
import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";

import { Alert, AlertDescription } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import {
  Card,
  CardAction,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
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
    <Card>
      <CardHeader>
        <CardTitle>AI analysis</CardTitle>
        <CardDescription>
          {overview.completed} analyzed, {overview.pending} waiting
          {overview.failed > 0 && `, ${overview.failed} failed`}. Messages are sent to Google
          Gemini ({overview.model}).
        </CardDescription>
        {running && (
          <CardAction>
            <Button variant="outline" disabled={busy} onClick={() => run(stopAnalysis)}>
              Stop
            </Button>
          </CardAction>
        )}
      </CardHeader>
      <CardContent className="flex flex-col gap-3">
        {running && job ? (
          <div className="flex flex-col gap-2">
            <progress
              className="h-2 w-full overflow-hidden rounded-full [&::-moz-progress-bar]:bg-primary [&::-webkit-progress-bar]:bg-muted [&::-webkit-progress-value]:bg-primary"
              aria-label="Analysis progress"
              value={processed}
              max={job.total}
            />
            <p className="text-sm text-muted-foreground tabular-nums">
              {processed} of {job.total} processed
            </p>
          </div>
        ) : !overview.configured ? (
          <p className="text-sm text-muted-foreground">
            Add your Gemini key to .env and restart the backend to start analyzing.
          </p>
        ) : remaining === 0 ? (
          <p className="text-sm text-muted-foreground">
            {overview.completed > 0
              ? "Every request has been analyzed."
              : "Import a CSV file first, then analyze its requests here."}
          </p>
        ) : (
          <div className="flex flex-wrap items-center gap-2">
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
        )}
        {problem && (
          <Alert variant={error ? "destructive" : "default"}>
            <CircleAlert aria-hidden />
            <AlertDescription>{problem}</AlertDescription>
          </Alert>
        )}
      </CardContent>
    </Card>
  );
}
