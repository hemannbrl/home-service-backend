"use client";

import { useState } from "react";
import { useParams } from "next/navigation";
import { useQuery } from "@tanstack/react-query";
import { Inbox, Mail, ExternalLink, ChevronDown } from "lucide-react";
import { endpoints } from "@/lib/endpoints";
import { Badge, Card, EmptyState, PageHeader, Skeleton } from "@/components/ui";
import { Callout } from "@/components/callout";
import type { Notification as Message } from "@/lib/types";

const URL_RE = /(https?:\/\/[^\s]+)/g;

// Pull any links out of the email body so the developer can click straight through
// to the report / quote / intake page the homeowner would receive.
function extractLinks(body: string): string[] {
  return (body.match(URL_RE) ?? []).map((u) => u.replace(/[.,)]+$/, ""));
}

function timeAgo(iso: string): string {
  const d = new Date(iso);
  return d.toLocaleString(undefined, { month: "short", day: "numeric", hour: "2-digit", minute: "2-digit" });
}

export default function ActivityPage() {
  const { orgId } = useParams<{ orgId: string }>();
  const { data, isLoading } = useQuery({
    queryKey: ["notifications", orgId],
    queryFn: () => endpoints.listNotifications(orgId),
    refetchInterval: 5000, // dev: pick up newly "sent" mail without a manual refresh
  });

  const items = data?.results ?? [];

  return (
    <div>
      <PageHeader title="Activity" subtitle="Every email the system sent — reports, quotes, intake links and invites." />

      <Callout tone="info" className="mb-5">
        This is the log of outbound messages. <strong>In development</strong>, emails aren&apos;t
        delivered — they print to the backend terminal <em>and</em> land here. Open a message to
        see its body and click the <strong>report / quote link</strong> the homeowner would receive.
        {typeof data?.pending_events === "number" && data.pending_events > 0 && (
          <> {" "}<span className="font-medium">{data.pending_events} event(s) still queued</span> — refreshing…</>
        )}
      </Callout>

      {isLoading ? (
        <div className="space-y-2">{[0, 1, 2].map((i) => <Skeleton key={i} className="h-16 w-full" />)}</div>
      ) : items.length === 0 ? (
        <EmptyState
          icon={<Inbox className="h-6 w-6" />}
          title="No messages yet"
          description="Send a report or a quote, or request info from a homeowner — it will show up here."
        />
      ) : (
        <Card className="divide-y divide-gray-100 p-0">
          {items.map((n) => <Row key={n.id} n={n} />)}
        </Card>
      )}
    </div>
  );
}

function Row({ n }: { n: Message }) {
  const [open, setOpen] = useState(false);
  const links = extractLinks(n.body);
  return (
    <div className="px-5 py-3.5">
      <button onClick={() => setOpen((o) => !o)} className="flex w-full items-center gap-3 text-left">
        <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-lg bg-brand/10 text-brand">
          <Mail className="h-4 w-4" />
        </div>
        <div className="min-w-0 flex-1">
          <div className="truncate font-medium text-gray-900">{n.subject}</div>
          <div className="truncate text-sm text-gray-500">
            To {n.recipient_email} · {timeAgo(n.created_at)}
          </div>
        </div>
        <Badge status={n.status === "sent" ? "published" : n.status === "failed" ? "cancelled" : "draft"}>
          {n.status}
        </Badge>
        <ChevronDown className={`h-4 w-4 text-gray-400 transition ${open ? "rotate-180" : ""}`} />
      </button>

      {open && (
        <div className="mt-3 space-y-3 pl-12">
          <pre className="whitespace-pre-wrap rounded-lg bg-gray-50 p-3 text-sm text-gray-700">{n.body}</pre>
          {links.length > 0 && (
            <div className="flex flex-wrap gap-2">
              {links.map((url) => (
                <a
                  key={url}
                  href={url}
                  target="_blank"
                  rel="noreferrer"
                  className="inline-flex items-center gap-1.5 rounded-lg border border-brand/30 bg-brand/5 px-3 py-1.5 text-sm font-medium text-brand transition hover:bg-brand/10"
                >
                  <ExternalLink className="h-3.5 w-3.5" /> Open link
                </a>
              ))}
            </div>
          )}
          {n.error && <p className="text-sm text-red-600">Error: {n.error}</p>}
        </div>
      )}
    </div>
  );
}
