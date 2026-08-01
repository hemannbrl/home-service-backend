"use client";

import { useEffect, useState } from "react";
import { useParams } from "next/navigation";
import Link from "next/link";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Download, ArrowLeft, MessageSquare, Send } from "lucide-react";
import { endpoints } from "@/lib/endpoints";
import { Badge, Button, Card, Spinner, Textarea } from "@/components/ui";
import { markReportSeen } from "@/lib/portal-unread";

export default function PortalReportDetail() {
  const { reportId } = useParams<{ reportId: string }>();
  const qc = useQueryClient();
  const [draft, setDraft] = useState("");

  const { data, isLoading, isError } = useQuery({
    queryKey: ["portal-report", reportId],
    queryFn: () => endpoints.portalReport(reportId),
    refetchInterval: 10000,
  });

  const send = useMutation({
    mutationFn: () => endpoints.portalReportMessage(reportId, draft.trim()),
    onSuccess: () => { setDraft(""); qc.invalidateQueries({ queryKey: ["portal-report", reportId] }); },
  });

  // Opening the report clears its unread badge; re-clears only when a new message
  // actually arrives (not on every 10s poll, which would spam the reports query).
  const msgCount = data?.messages.length;
  useEffect(() => {
    if (data) { markReportSeen(reportId); qc.invalidateQueries({ queryKey: ["portal-reports"] }); }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [msgCount, reportId]);

  if (isLoading) return <div className="flex justify-center py-20"><Spinner className="h-6 w-6" /></div>;
  if (isError || !data) return <p className="text-gray-500">This report is unavailable.</p>;

  const s = data.snapshot_data;
  const fmt = (iso: string) => new Date(iso).toLocaleString(undefined, { month: "short", day: "numeric", hour: "2-digit", minute: "2-digit" });

  return (
    <div className="space-y-6">
      <Link href="/portal/reports" className="inline-flex items-center gap-1 text-sm text-gray-500 hover:text-brand">
        <ArrowLeft className="h-4 w-4" /> All reports
      </Link>

      <div className="rounded-2xl bg-gradient-to-br from-brand-700 to-brand-500 p-6 text-white">
        <h1 className="text-2xl font-semibold">{data.property_address || data.reference}</h1>
        <p className="text-white/80">{data.organization} · {data.reference}</p>
        {data.pdf_url && (
          <a href={data.pdf_url} target="_blank" rel="noreferrer" className="mt-4 inline-flex items-center gap-2 rounded-lg bg-white/15 px-4 py-2 text-sm font-medium backdrop-blur transition hover:bg-white/25">
            <Download className="h-4 w-4" /> Download PDF
          </a>
        )}
      </div>

      <section>
        <h2 className="mb-3 text-lg font-semibold">Findings</h2>
        <div className="space-y-3">
          {(s.findings ?? []).length === 0 && <p className="text-gray-500">No findings recorded.</p>}
          {(s.findings ?? []).map((f) => (
            <Card key={f.id}>
              <div className="mb-1 flex items-start justify-between gap-3">
                <span className="font-medium text-gray-900">{f.title}</span>
                <Badge status={f.severity}>{f.severity}</Badge>
              </div>
              {f.description && <p className="text-sm text-gray-600">{f.description}</p>}
              {f.recommended_action && (
                <p className="mt-2 rounded-lg bg-brand/5 px-3 py-2 text-sm text-brand-700">Recommended: {f.recommended_action}</p>
              )}
            </Card>
          ))}
        </div>
      </section>

      <section>
        <h2 className="mb-3 flex items-center gap-2 text-lg font-semibold"><MessageSquare className="h-5 w-5 text-brand" /> Messages</h2>
        <Card className="p-0">
          <div className="max-h-96 space-y-3 overflow-y-auto p-5">
            {data.messages.length === 0 ? (
              <p className="py-6 text-center text-sm text-gray-400">Ask {data.organization} a question about your report.</p>
            ) : (
              data.messages.map((m) => {
                const mine = m.author_role !== "inspector";
                return (
                  <div key={m.id} className={`flex ${mine ? "justify-end" : "justify-start"}`}>
                    <div className={`max-w-[80%] rounded-2xl px-4 py-2.5 text-sm shadow-sm ${mine ? "bg-brand text-white" : "bg-gray-100 text-gray-800"}`}>
                      <div className="whitespace-pre-wrap leading-relaxed">{m.body}</div>
                      <div className={`mt-1 text-[11px] ${mine ? "text-white/70" : "text-gray-400"}`}>
                        {m.author_role === "inspector" ? m.author_name || "Inspector" : "You"} · {fmt(m.created_at)}
                      </div>
                    </div>
                  </div>
                );
              })
            )}
          </div>
          <form onSubmit={(e) => { e.preventDefault(); if (draft.trim()) send.mutate(); }} className="flex items-end gap-2 border-t border-gray-100 p-4">
            <Textarea placeholder="Write a message…" value={draft} onChange={(e) => setDraft(e.target.value)} rows={2} className="flex-1" />
            <Button type="submit" loading={send.isPending} disabled={!draft.trim()}><Send className="h-4 w-4" /> Send</Button>
          </form>
        </Card>
      </section>
    </div>
  );
}
