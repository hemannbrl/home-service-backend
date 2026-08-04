"use client";

import { useState } from "react";
import { useParams } from "next/navigation";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Megaphone, Send } from "lucide-react";
import { endpoints } from "@/lib/endpoints";
import { toApiError } from "@/lib/api";
import { Button, Card, Field, Input, PageHeader, Select, Skeleton, Textarea } from "@/components/ui";
import { useToast } from "@/components/toast";

const SEGMENTS = [["all", "All customers"], ["past_customers", "Past customers"], ["no_review", "Customers without a review"]];
const SEG_LABEL = Object.fromEntries(SEGMENTS);

export default function MarketingPage() {
  const { orgId } = useParams<{ orgId: string }>();
  const qc = useQueryClient();
  const toast = useToast();
  const [segment, setSegment] = useState("all");
  const [subject, setSubject] = useState("");
  const [body, setBody] = useState("");
  const [goal, setGoal] = useState("");
  const draft = useMutation({
    mutationFn: () => endpoints.draftMarketing(orgId, goal),
    onSuccess: (r) => {
      if (r.output_json.subject) setSubject(r.output_json.subject);
      if (r.output_json.body) setBody(r.output_json.body);
    },
    onError: (e) => toast.notify(toApiError(e).detail, "error"),
  });

  const campaigns = useQuery({ queryKey: ["campaigns", orgId], queryFn: () => endpoints.listCampaigns(orgId) });

  const send = useMutation({
    mutationFn: () => endpoints.sendCampaign(orgId, { segment, subject, body }),
    onSuccess: (r) => { setSubject(""); setBody(""); qc.invalidateQueries({ queryKey: ["campaigns", orgId] }); toast.notify(`Sent to ${r.recipient_count} customer(s)`, "success"); },
    onError: (e) => toast.notify(toApiError(e).detail, "error"),
  });

  return (
    <div>
      <PageHeader title="Marketing" subtitle="Email your customers — announcements, promotions, re-engagement." />

      <div className="grid gap-6 md:grid-cols-3">
        <Card className="md:col-span-2 h-fit">
          <h2 className="mb-4 flex items-center gap-2 font-semibold"><Megaphone className="h-4 w-4 text-brand" /> New campaign</h2>

          <div className="mb-4 rounded-lg border border-dashed border-brand/40 bg-brand/5 p-3">
            <label className="mb-1 block text-sm font-medium text-gray-700">Draft with AI — describe the goal</label>
            <div className="flex gap-2">
              <Input
                placeholder="e.g. win back customers we haven't seen in a year"
                value={goal}
                onChange={(e) => setGoal(e.target.value)}
                onKeyDown={(e) => { if (e.key === "Enter" && goal.trim()) draft.mutate(); }}
              />
              <Button variant="secondary" onClick={() => draft.mutate()} disabled={!goal.trim() || draft.isPending}>
                {draft.isPending ? "Drafting…" : "✨ Draft"}
              </Button>
            </div>
          </div>

          <form onSubmit={(e) => { e.preventDefault(); if (subject && body) send.mutate(); }} className="space-y-4">
            <Field label="Send to">
              <Select value={segment} onChange={(e) => setSegment(e.target.value)}>
                {SEGMENTS.map(([v, l]) => <option key={v} value={v}>{l}</option>)}
              </Select>
            </Field>
            <Field label="Subject"><Input value={subject} onChange={(e) => setSubject(e.target.value)} required placeholder="Spring gutter special — 15% off" /></Field>
            <Field label="Message"><Textarea value={body} onChange={(e) => setBody(e.target.value)} rows={8} required placeholder="Hi there,&#10;&#10;…" /></Field>
            <Button type="submit" loading={send.isPending} disabled={!subject || !body}><Send className="h-4 w-4" /> Send campaign</Button>
          </form>
        </Card>

        <div>
          <h2 className="mb-3 font-semibold">Recent campaigns</h2>
          {campaigns.isLoading ? (
            <div className="space-y-2">{[0, 1].map((i) => <Skeleton key={i} className="h-14 w-full" />)}</div>
          ) : (campaigns.data ?? []).length === 0 ? (
            <Card className="text-sm text-gray-500">No campaigns yet.</Card>
          ) : (
            <Card className="divide-y divide-gray-100 p-0">
              {campaigns.data!.map((c) => (
                <div key={c.id} className="px-4 py-3">
                  <div className="font-medium text-gray-900">{c.subject}</div>
                  <div className="text-xs text-gray-500">{SEG_LABEL[c.segment] ?? c.segment} · {c.recipient_count} sent · {new Date(c.created_at).toLocaleDateString()}</div>
                </div>
              ))}
            </Card>
          )}
        </div>
      </div>
    </div>
  );
}
