"use client";

import { useState } from "react";
import { useParams } from "next/navigation";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Download, ShieldCheck, MessageSquare, FileText, Wrench, Plus, Trash2 } from "lucide-react";
import { endpoints } from "@/lib/endpoints";
import { Badge, Button, Card, Select, Spinner, Textarea } from "@/components/ui";
import { AskReport } from "./AskReport";

type Message = { id: string; author_name: string; author_role?: "client" | "inspector"; body: string; created_at: string };
type RepairItem = { id: string; finding_id: string; title: string; severity: string; action: string; note: string; author_name: string; created_at: string };

type PublicReport = {
  version: number;
  published_at: string | null;
  pdf_url: string | null;
  photos: Array<{ id: string; filename: string; url: string }>;
  messages?: Message[];
  repair_items?: RepairItem[];
  snapshot_data: {
    organization?: { name?: string };
    customer?: { name?: string };
    property?: { address?: string };
    findings?: Array<{ id: string; title: string; description?: string; severity: string; recommended_action?: string }>;
  };
};

const ACTION_LABEL: Record<string, string> = { repair: "Repair", replace: "Replace", credit: "Credit", info: "More info" };

export default function PublicReportPage() {
  const { token } = useParams<{ token: string }>();
  const qc = useQueryClient();
  const [comment, setComment] = useState("");
  const [notice, setNotice] = useState<string | null>(null);

  const { data, isLoading, isError } = useQuery<PublicReport>({
    queryKey: ["public-report", token],
    queryFn: () => endpoints.publicReport(token) as Promise<PublicReport>,
    retry: false,
  });

  const postComment = useMutation({
    mutationFn: () =>
      endpoints.publicReportComment(token, { author_name: data?.snapshot_data?.customer?.name ?? "", body: comment }),
    onSuccess: () => {
      setComment("");
      setNotice("Message sent.");
      qc.invalidateQueries({ queryKey: ["public-report", token] });
    },
  });

  const addRepair = useMutation({
    mutationFn: (body: { finding_id: string; title: string; severity: string; action: string }) =>
      endpoints.publicAddRepairItem(token, { ...body, author_name: data?.snapshot_data?.customer?.name ?? "" }),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["public-report", token] }),
  });
  const removeRepair = useMutation({
    mutationFn: (id: string) => endpoints.publicRemoveRepairItem(token, id),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["public-report", token] }),
  });

  if (isLoading)
    return (
      <main className="flex min-h-screen items-center justify-center">
        <Spinner className="h-6 w-6" />
      </main>
    );

  if (isError || !data)
    return (
      <main className="flex min-h-screen flex-col items-center justify-center gap-2 px-4 text-center">
        <div className="rounded-full bg-gray-100 p-3 text-gray-400"><FileText className="h-6 w-6" /></div>
        <h1 className="text-lg font-semibold">Report unavailable</h1>
        <p className="text-sm text-gray-500">This link is invalid, expired, or has been revoked.</p>
      </main>
    );

  const s = data.snapshot_data;
  const fmt = (iso: string) =>
    new Date(iso).toLocaleString(undefined, { month: "short", day: "numeric", hour: "2-digit", minute: "2-digit" });

  return (
    <main className="min-h-screen bg-gray-50 pb-16">
      {/* Branded hero */}
      <div className="bg-gradient-to-br from-brand-700 to-brand-500 text-white">
        <div className="mx-auto max-w-3xl px-5 py-10">
          <div className="mb-2 flex items-center gap-2 text-sm text-white/80">
            <ShieldCheck className="h-4 w-4" /> Secure inspection report
          </div>
          <h1 className="text-2xl font-semibold tracking-tight sm:text-3xl">{s.organization?.name}</h1>
          <p className="mt-1 text-white/85">{s.property?.address}</p>
          <p className="text-sm text-white/70">Prepared for {s.customer?.name} · Report v{data.version}</p>
          {data.pdf_url && (
            <a href={data.pdf_url} target="_blank" rel="noreferrer" className="mt-4 inline-flex">
              <span className="inline-flex items-center gap-2 rounded-lg bg-white/15 px-4 py-2 text-sm font-medium backdrop-blur transition hover:bg-white/25">
                <Download className="h-4 w-4" /> Download PDF
              </span>
            </a>
          )}
        </div>
      </div>

      <div className="mx-auto max-w-3xl space-y-8 px-5 py-8">
        {/* Findings */}
        <section>
          <h2 className="mb-1 text-lg font-semibold">Findings</h2>
          <p className="mb-3 text-sm text-gray-500">Add any finding to your repair request list below to send to the seller or agent.</p>
          <div className="space-y-3">
            {(s.findings ?? []).map((f) => {
              const added = (data.repair_items ?? []).some((r) => r.finding_id === f.id);
              return (
                <Card key={f.id} className="animate-slide-up">
                  <div className="mb-1 flex items-start justify-between gap-3">
                    <span className="font-medium text-gray-900">{f.title}</span>
                    <Badge status={f.severity}>{f.severity}</Badge>
                  </div>
                  {f.description && <p className="text-sm text-gray-600">{f.description}</p>}
                  {f.recommended_action && (
                    <p className="mt-2 rounded-lg bg-brand/5 px-3 py-2 text-sm text-brand-700">
                      Recommended: {f.recommended_action}
                    </p>
                  )}
                  <div className="mt-3">
                    {added ? (
                      <span className="inline-flex items-center gap-1 text-sm font-medium text-emerald-600"><Wrench className="h-3.5 w-3.5" /> In your request list</span>
                    ) : (
                      <button
                        onClick={() => addRepair.mutate({ finding_id: f.id, title: f.title, severity: f.severity, action: "repair" })}
                        className="inline-flex items-center gap-1 rounded-lg border border-brand/30 bg-brand/5 px-2.5 py-1.5 text-sm font-medium text-brand transition hover:bg-brand/10"
                      >
                        <Plus className="h-3.5 w-3.5" /> Add to repair request
                      </button>
                    )}
                  </div>
                </Card>
              );
            })}
            {(s.findings ?? []).length === 0 && <p className="text-gray-500">No findings recorded.</p>}
          </div>
        </section>

        {/* Ask about the report */}
        <section><AskReport token={token} /></section>

        {/* Repair request list */}
        {(data.repair_items ?? []).length > 0 && (
          <section>
            <h2 className="mb-1 flex items-center gap-2 text-lg font-semibold"><Wrench className="h-5 w-5 text-brand" /> Your repair request list</h2>
            <p className="mb-3 text-sm text-gray-500">Choose what you&apos;re requesting for each item. Your inspector can see this list.</p>
            <Card className="divide-y divide-gray-100 p-0">
              {(data.repair_items ?? []).map((item) => (
                <div key={item.id} className="flex items-center gap-3 px-4 py-3">
                  <div className="min-w-0 flex-1">
                    <div className="truncate font-medium text-gray-900">{item.title}</div>
                    {item.severity && <div className="text-xs capitalize text-gray-400">{item.severity}</div>}
                  </div>
                  <Select
                    value={item.action}
                    onChange={(e) => {
                      // Re-create with the new action (no in-place edit endpoint in v1).
                      removeRepair.mutate(item.id);
                      addRepair.mutate({ finding_id: item.finding_id, title: item.title, severity: item.severity, action: e.target.value });
                    }}
                    className="w-32"
                  >
                    {Object.entries(ACTION_LABEL).map(([v, l]) => <option key={v} value={v}>{l}</option>)}
                  </Select>
                  <button onClick={() => removeRepair.mutate(item.id)} className="rounded-lg p-2 text-gray-400 transition hover:bg-gray-100 hover:text-red-600" title="Remove">
                    <Trash2 className="h-4 w-4" />
                  </button>
                </div>
              ))}
            </Card>
          </section>
        )}

        {/* Photos */}
        {data.photos.length > 0 && (
          <section>
            <h2 className="mb-3 text-lg font-semibold">Photos</h2>
            <div className="grid grid-cols-2 gap-3 sm:grid-cols-3">
              {data.photos.map((p) => (
                // eslint-disable-next-line @next/next/no-img-element
                <img
                  key={p.id}
                  src={p.url}
                  alt={p.filename}
                  className="h-32 w-full rounded-xl border border-gray-200 object-cover shadow-card transition hover:shadow-soft"
                />
              ))}
            </div>
          </section>
        )}

        {/* Conversation */}
        <section>
          <h2 className="mb-3 text-lg font-semibold">Messages</h2>
          <Card className="p-0">
            <div className="max-h-96 space-y-3 overflow-y-auto p-5">
              {(data.messages ?? []).length === 0 ? (
                <div className="flex flex-col items-center gap-2 py-8 text-center text-gray-400">
                  <MessageSquare className="h-6 w-6" />
                  <p className="text-sm">Have a question about your report? Send {s.organization?.name ?? "your inspector"} a message below.</p>
                </div>
              ) : (
                (data.messages ?? []).map((m) => {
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
            <form onSubmit={(e) => { e.preventDefault(); postComment.mutate(); }} className="flex items-end gap-2 border-t border-gray-100 p-4">
              <Textarea
                placeholder="Write a message…"
                value={comment}
                onChange={(e) => setComment(e.target.value)}
                rows={2}
                required
                className="flex-1"
              />
              <Button type="submit" loading={postComment.isPending} disabled={!comment.trim()}>Send</Button>
            </form>
          </Card>
        </section>

        {notice && <p className="text-center text-sm font-medium text-emerald-700">{notice}</p>}
      </div>
    </main>
  );
}
