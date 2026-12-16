import {
  approvalLabels,
  categoryLabels,
  entityLabels,
  priorityLabels,
  reviewLabels,
  statusLabels,
} from "@/lib/labels";
import type { AuditEntry, AuditListItem } from "@/types/api";

const fields = {
  status: { label: "Status", options: statusLabels },
  category: { label: "Category", options: categoryLabels },
  priority: { label: "Priority", options: priorityLabels },
};

function describeValue(entry: AuditEntry, field: keyof typeof fields): string {
  const { label, options } = fields[field];
  const name = (value: string | null | undefined) =>
    value ? ((options as Record<string, string>)[value] ?? value) : null;
  const before = name(entry.old_value?.[field]);
  const after = name(entry.new_value?.[field]);
  return before ? `${label} changed from ${before} to ${after}` : `${label} set to ${after}`;
}

/** Names the record that an entry is about, such as "Request REQ-1001". */
export const nameEntry = (entry: AuditListItem) =>
  `${entityLabels[entry.entity_type]} ${entry.entity_name ?? entry.entity_id}`;

/** Says in plain words what an audit log entry records. */
export function describeEntry(entry: AuditEntry): string {
  switch (entry.action) {
    case "status_changed":
      return describeValue(entry, "status");
    case "category_changed":
      return describeValue(entry, "category");
    case "priority_changed":
      return describeValue(entry, "priority");
    case "review_changed": {
      const status = entry.new_value?.review_status as keyof typeof reviewLabels;
      return status === "pending" ? "Review reopened" : reviewLabels[status];
    }
    case "analyzed_again": {
      const changes = (["category", "priority"] as const)
        .filter((field) => entry.old_value?.[field] !== entry.new_value?.[field])
        .map((field) => describeValue(entry, field));
      return ["Analyzed by the AI on request", ...changes].join(". ");
    }
    case "note_added":
      return "Note added";
    case "note_edited":
      return "Note edited";
    case "note_deleted":
      return "Note deleted";
    case "deleted":
      return "Moved to the bin";
    case "deleted_for_good":
      return "Deleted for good";
    case "restored":
      return "Restored from the bin";
    case "example_allowed":
      return "Correction allowed as an example for the AI";
    case "example_refused":
      return "Correction no longer used as an example for the AI";
    case "emails_imported": {
      const count = Number(entry.new_value?.count ?? 0);
      return count === 1 ? "1 email imported" : `${count} emails imported`;
    }
    case "report_generated":
      return "Report created";
    case "approval_changed": {
      const status = entry.new_value?.approval_status as keyof typeof approvalLabels;
      if (entry.old_value?.approval_status === "done") return "No longer marked as done";
      if (status === "done") return "Marked as done";
      return status === "pending" ? "Decision taken back" : approvalLabels[status];
    }
    default:
      return entry.action;
  }
}
