// Lightweight per-report "unread" tracking for the homeowner portal, stored
// locally. A report has an unread reply when its latest inspector message is
// newer than the last time the client opened that report.

const KEY = "portal_report_seen";

function readSeen(): Record<string, string> {
  if (typeof window === "undefined") return {};
  try {
    return JSON.parse(window.localStorage.getItem(KEY) || "{}");
  } catch {
    return {};
  }
}

export function markReportSeen(reportId: string) {
  if (typeof window === "undefined") return;
  const seen = readSeen();
  seen[reportId] = new Date().toISOString();
  window.localStorage.setItem(KEY, JSON.stringify(seen));
}

export function isReportUnread(reportId: string, lastReplyAt: string | null): boolean {
  if (!lastReplyAt) return false;
  const seen = readSeen()[reportId];
  return !seen || new Date(lastReplyAt).getTime() > new Date(seen).getTime();
}
