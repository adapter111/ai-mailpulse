import type {
  ApprovalStatus,
  BinKind,
  Category,
  EntityType,
  Priority,
  RequestStatus,
  ReviewStatus,
  Sentiment,
  Trend,
} from "@/types/api";

export const categoryLabels: Record<Category, string> = {
  delivery: "Delivery",
  refund: "Refund",
  payment: "Payment",
  product_question: "Product question",
  product_complaint: "Product complaint",
  technical_issue: "Technical issue",
  positive_feedback: "Positive feedback",
  other: "Other",
};

export const priorityLabels: Record<Priority, string> = {
  critical: "Critical",
  high: "High",
  medium: "Medium",
  low: "Low",
};

export const sentimentLabels: Record<Sentiment, string> = {
  positive: "Positive",
  neutral: "Neutral",
  negative: "Negative",
};

const languageNames = new Intl.DisplayNames(["en"], { type: "language" });

/** Turns a language code such as "pl" into "Polish". */
export const languageLabel = (code: string) =>
  code === "und" ? "Unknown" : (languageNames.of(code) ?? code);

export const statusLabels: Record<RequestStatus, string> = {
  new: "New",
  in_progress: "In progress",
  resolved: "Resolved",
  closed: "Closed",
};

// Dates without a time zone are imported as UTC, so showing UTC matches the CSV file.
const sentFormat = new Intl.DateTimeFormat("en", {
  dateStyle: "medium",
  timeStyle: "short",
  timeZone: "UTC",
});

export const formatSentAt = (value: string | null) =>
  value ? sentFormat.format(new Date(value)) : "Unknown";

/** The day a request was sent, for lists. Also in UTC. */
export const formatSentDay = (value: string | null) => (value ? formatDay(value) : "");

export const approvalLabels: Record<ApprovalStatus, string> = {
  pending: "Waiting",
  approved: "Approved",
  done: "Done",
  rejected: "Rejected",
};

export const reviewLabels: Record<ReviewStatus, string> = {
  pending: "Not reviewed",
  accepted: "AI result accepted",
  modified: "AI result corrected",
  rejected: "AI result rejected",
};

export const entityLabels: Record<EntityType, string> = {
  import: "Import",
  request: "Request",
  report: "Report",
  action: "Action",
};

export const binLabels: Record<BinKind, string> = {
  import: "Import",
  request: "Request",
  report: "Report",
  log: "Log entry",
};

export function trendLabel({ kind, value }: Trend): string {
  switch (kind) {
    case "total":
      return "All requests";
    case "category":
      return categoryLabels[value as Category];
    case "priority":
      return `${priorityLabels[value as Priority]} priority`;
    case "sentiment":
      return `${sentimentLabels[value as Sentiment]} sentiment`;
  }
}

const createdFormat = new Intl.DateTimeFormat("en", { dateStyle: "medium", timeStyle: "short" });

export const formatCreatedAt = (value: string) => createdFormat.format(new Date(value));

const dayFormat = new Intl.DateTimeFormat("en", {
  day: "numeric",
  month: "short",
  timeZone: "UTC",
});

export const formatDay = (value: string) => dayFormat.format(new Date(value));
