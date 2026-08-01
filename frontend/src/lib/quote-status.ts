// Display labels for quote statuses on the inspector side. The internal
// "approved" state is shown as "Sent" per product wording.
const LABELS: Record<string, string> = {
  draft: "Draft",
  sent: "Sent",
  approved: "Sent",
  declined: "Declined",
};

export function quoteStatusLabel(status: string): string {
  return LABELS[status] ?? status;
}
