import { connection } from "next/server";

import type {
  ActionItem,
  AnalysisOverview,
  ApprovalStatus,
  AuditPage,
  BinItem,
  DashboardBreakdown,
  DashboardSummary,
  Health,
  ImportRecord,
  LearningOverview,
  Mailbox,
  RequestDetail,
  ReportDetail,
  ReportSummary,
  RequestPage,
  TrendOverview,
} from "@/types/api";

/**
 * Calls the FastAPI backend. Server Components only: API_URL is not exposed to the browser.
 * Returns null when the backend can't be reached or fails, so pages can show an error state.
 */
async function get<T>(path: string, acceptStatus: number[] = []): Promise<T | null> {
  await connection();
  const baseUrl = process.env.API_URL ?? "http://127.0.0.1:8000";
  try {
    const response = await fetch(`${baseUrl}/api${path}`, {
      signal: AbortSignal.timeout(10_000),
    });
    if (!response.ok && !acceptStatus.includes(response.status)) {
      console.error(`GET ${path} failed with status ${response.status}`);
      return null;
    }
    return (await response.json()) as T;
  } catch (error) {
    console.error(`GET ${path} failed`, error);
    return null;
  }
}

export const getDashboardSummary = () => get<DashboardSummary>("/dashboard/summary");

// The health endpoint answers 503 with a normal body when the database is down.
// It is asked right after a failed request, when the backend may just have closed the shared
// connection, so one failure is not proof that the backend is down.
export const getHealth = async () =>
  (await get<Health>("/health", [503])) ?? (await get<Health>("/health", [503]));

export const getImports = () => get<ImportRecord[]>("/imports");

export const getAnalysis = () => get<AnalysisOverview>("/analysis");

export const getDashboardBreakdown = () => get<DashboardBreakdown>("/dashboard/breakdown");

export const getRequests = (query: string) => get<RequestPage>(`/requests?${query}`);

/** Returns "missing" when there is no such record, and null when the backend fails. */
async function getOne<T extends object>(path: string, id: string): Promise<T | "missing" | null> {
  const result = await get<T | { detail: unknown }>(`${path}/${encodeURIComponent(id)}`, [
    404, 422,
  ]);
  return result && "detail" in result ? "missing" : result;
}

export const getRequest = (id: string) => getOne<RequestDetail>("/requests", id);

export const getTrends = () => get<TrendOverview>("/dashboard/trends");

export const getReports = () => get<ReportSummary[]>("/reports");

export const getReport = (id: string) => getOne<ReportDetail>("/reports", id);

export const getActions = (status: ApprovalStatus | null) =>
  get<ActionItem[]>(`/actions${status ? `?approval_status=${status}` : ""}`);

export const getAudit = (query: string) => get<AuditPage>(`/audit?${query}`);

export const getLearning = () => get<LearningOverview>("/learning");

export const getMailbox = () => get<Mailbox>("/mailbox");

export const getBin = () => get<BinItem[]>("/bin");
