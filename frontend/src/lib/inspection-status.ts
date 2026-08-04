// The inspection lifecycle has several internal states (draft, scheduled,
// in_progress, submitted, under_review, approved, published, cancelled). Inspectors
// only care about three: it's being worked on, it's been sent to the client, or it
// was cancelled. Collapse the internal states into that view for display.

export function inspectionStatusLabel(status: string): string {
  if (status === "cancelled") return "Cancelled";
  if (status === "published") return "Sent to client";
  return "In progress";
}

export function inspectionStatusTone(status: string): string {
  if (status === "cancelled") return "gray";
  if (status === "published") return "green";
  return "blue";
}
