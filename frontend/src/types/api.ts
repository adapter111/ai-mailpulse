export type DashboardSummary = {
  total_requests: number;
  open_requests: number;
  new_requests: number;
  needs_review: number;
  total_imports: number;
};

export type Health = {
  status: "ok" | "degraded";
  database: boolean;
  gemini_configured: boolean;
};

export type ImportRecord = {
  id: number;
  filename: string;
  total_records: number;
  processed_records: number;
  failed_records: number;
  duplicate_records: number;
  status: "pending" | "processing" | "completed" | "failed";
  source: "csv" | "email";
  created_at: string;
};

/** See `app/schemas/mailbox.py`. */
export type Mailbox = {
  address: string | null;
  server: string | null;
  suggested_server: string | null;
  subject_prefix: string;
  check_automatically: boolean;
  check_interval_minutes: number;
  analyze_automatically: boolean;
  password_set: boolean;
  gemini_configured: boolean;
  last_checked_at: string | null;
  last_error: string | null;
};

export type MailboxUpdate = Pick<
  Mailbox,
  | "address"
  | "server"
  | "subject_prefix"
  | "check_automatically"
  | "check_interval_minutes"
  | "analyze_automatically"
>;

export type MailCheckResult = {
  imported: number;
  duplicates: number;
  skipped: number;
  more: boolean;
  analysis_started: boolean;
  mailbox: Mailbox;
};

export type ColumnMapping = {
  customer_message: string | null;
  external_id: string | null;
  submitted_at: string | null;
};

export type ImportPreview = {
  filename: string;
  total_rows: number;
  columns: string[];
  sample_rows: string[][];
  missing_values: Record<string, number>;
  mapping: ColumnMapping;
  check: {
    ready: number;
    duplicates: number;
    failed: number;
    unreadable_dates: number;
    issues: { line: number; reason: string }[];
  } | null;
};

export type AnalysisOverview = {
  configured: boolean;
  model: string;
  pending: number;
  completed: number;
  failed: number;
  job: {
    running: boolean;
    total: number;
    completed: number;
    failed: number;
    message: string | null;
  } | null;
};

export type Category =
  | "delivery"
  | "refund"
  | "payment"
  | "product_question"
  | "product_complaint"
  | "technical_issue"
  | "positive_feedback"
  | "other";
export type Priority = "low" | "medium" | "high" | "critical";
export type Sentiment = "positive" | "neutral" | "negative";
export type RequestStatus = "new" | "in_progress" | "resolved" | "closed";

export type Share<T> = { value: T; count: number; percent: number };

export type DashboardBreakdown = {
  by_category: Share<Category>[];
  by_priority: Share<Priority>[];
  by_sentiment: Share<Sentiment>[];
  by_language: Share<string>[];
  uncategorized: number;
};

export type RequestListItem = {
  id: number;
  external_id: string | null;
  customer_message: string;
  summary: string | null;
  sentiment: Sentiment | null;
  /** A code such as "pl". */
  language: string | null;
  needs_review: boolean;
  category: Category | null;
  priority: Priority | null;
  status: RequestStatus;
  submitted_at: string | null;
};

/** The tabs on the Requests page. */
export type RequestView = "new" | "in_progress" | "resolved" | "all";

export type RequestPage = {
  items: RequestListItem[];
  total: number;
  view_counts: Record<RequestView, number>;
  page: number;
  pages: number;
};

export type Analysis = {
  id: number;
  model_name: string;
  category: Category;
  priority: Priority;
  sentiment: Sentiment;
  summary: string;
  suggested_action: string;
  confidence_level: "low" | "medium" | "high";
  reasoning: string;
  language: string | null;
  /** In English. Empty if the message already is. */
  translation: string | null;
  requires_human_review: boolean;
  review_status: ReviewStatus;
  /** How many earlier corrections the AI got as examples. */
  example_count: number;
  created_at: string;
};

export type ReviewStatus = "pending" | "accepted" | "modified" | "rejected";

export type AuditEntry = {
  id: number;
  action: string;
  old_value: Record<string, string | null> | null;
  new_value: Record<string, string | null> | null;
  created_at: string;
};

export type EntityType = "import" | "request" | "report" | "action";

export type AuditListItem = AuditEntry & {
  entity_type: EntityType;
  entity_id: number;
  entity_name: string | null;
  entity_exists: boolean;
};

export type BinKind = "import" | "request" | "report" | "log";

export type BinTarget = { kind: BinKind; id: number };

export type BinItem = {
  kind: BinKind;
  id: number;
  name: string | null;
  entry: AuditListItem | null;
  deleted_at: string;
  expires_at: string;
};

export type AuditPage = {
  items: AuditListItem[];
  total: number;
  page: number;
  pages: number;
};

export type RequestNote = { id: number; content: string; created_at: string };

export type RequestDetail = {
  id: number;
  external_id: string | null;
  customer_message: string;
  category: Category | null;
  priority: Priority | null;
  status: RequestStatus;
  analysis_status: "pending" | "completed" | "failed";
  submitted_at: string | null;
  imported_at: string;
  filename: string;
  /** Only for emails. */
  sender: string | null;
  analysis: Analysis | null;
  earlier_analyses: Analysis[];
  notes: RequestNote[];
  history: AuditEntry[];
};

export type Trend = {
  kind: "total" | "category" | "priority" | "sentiment";
  value: string | null;
  previous: number;
  recent: number;
  change_percent: number | null;
  direction: "rising" | "falling";
};

export type TrendOverview = {
  weeks: {
    start: string;
    end: string;
    total: number;
    by_category: Record<Category, number>;
  }[];
  period_weeks: number;
  trends: Trend[];
  analysis_complete: boolean;
};

export type ApprovalStatus = "pending" | "approved" | "done" | "rejected";

export type ActionItem = {
  id: number;
  report_id: number;
  title: string;
  description: string;
  priority: Priority;
  source_data: {
    category?: Category;
    count?: number;
    percent?: number;
    trend?: Trend | null;
  };
  suggested_next_step: string;
  approval_status: ApprovalStatus;
  created_at: string;
};

export type ReportSummary = {
  id: number;
  title: string;
  filename: string;
  executive_summary: string;
  created_at: string;
};

export type ReportDetail = ReportSummary & {
  content: {
    key_problems: { title: string; detail: string }[];
    sentiment_overview: string;
    trend_overview: string;
    risks: string[];
    recommendations: string[];
  };
  statistics: {
    total_requests: number;
    analyzed_requests: number;
    open_requests: number;
    needs_review: number;
    first_date: string | null;
    last_date: string | null;
    period_weeks: number;
    trends: Trend[];
    unverified_numbers: string[];
  };
  actions: ActionItem[];
};

/** A request where a person changed the AI's category or priority. */
export type Correction = {
  request_id: number;
  external_id: string | null;
  customer_message: string;
  summary: string;
  ai_category: Category;
  ai_priority: Priority;
  category: Category;
  priority: Priority;
  corrected_at: string;
  use_as_example: boolean;
  /** Whether it is among the examples the AI gets at the moment. */
  sent: boolean;
};

export type Agreement = {
  reviewed: number;
  agreed: number;
  percent: number | null;
};

export type LearningOverview = {
  enabled: boolean;
  example_limit: number;
  overall: Agreement;
  category_changes: number;
  priority_changes: number;
  rejected: number;
  by_category: (Agreement & { category: Category })[];
  without_examples: Agreement;
  with_examples: Agreement;
  corrections: Correction[];
  total_corrections: number;
};
