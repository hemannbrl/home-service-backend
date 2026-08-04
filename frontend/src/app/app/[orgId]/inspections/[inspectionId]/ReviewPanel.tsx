"use client";

import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { endpoints } from "@/lib/endpoints";
import { toApiError } from "@/lib/api";
import { Badge, Button, Card, Input, Label } from "@/components/ui";
import type { AIRequest, Finding } from "@/lib/types";

const SEVERITIES = ["info", "low", "medium", "high", "critical"];

export function ReviewPanel({ orgId, inspectionId }: { orgId: string; inspectionId: string }) {
  const qc = useQueryClient();
  const [finding, setFinding] = useState({ title: "", severity: "medium", recommended_action: "" });
  const [ai, setAi] = useState<AIRequest | null>(null);
  const [msg, setMsg] = useState<string | null>(null);

  const { data: findings } = useQuery({
    queryKey: ["findings", orgId, inspectionId],
    queryFn: () => endpoints.listFindings(orgId, inspectionId),
  });
  const { data: reports } = useQuery({
    queryKey: ["reports", orgId, inspectionId],
    queryFn: () => endpoints.listReports(orgId, inspectionId),
  });

  const addFinding = useMutation({
    mutationFn: () => endpoints.createFinding(orgId, inspectionId, finding as Partial<Finding>),
    onSuccess: () => {
      setFinding({ title: "", severity: "medium", recommended_action: "" });
      qc.invalidateQueries({ queryKey: ["findings", orgId, inspectionId] });
    },
    onError: (e) => setMsg(toApiError(e).detail),
  });

  const genSummary = useMutation({
    mutationFn: () => endpoints.generateSummary(orgId, inspectionId),
    onSuccess: (r) => setAi(r),
    onError: (e) => setMsg(toApiError(e).detail),
  });

  const acceptSummary = useMutation({
    mutationFn: () => endpoints.acceptAI(orgId, ai!.id),
    onSuccess: (r) => setAi(r),
  });

  const genReport = useMutation({
    mutationFn: () => endpoints.generateReport(orgId, inspectionId),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["reports", orgId, inspectionId] }),
    onError: (e) => setMsg(toApiError(e).detail),
  });

  const reviewReport = useMutation({
    mutationFn: (reportId: string) => endpoints.reviewReport(orgId, reportId),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["reports", orgId, inspectionId] }),
    onError: (e) => setMsg(toApiError(e).detail),
  });

  return (
    <div className="mt-8 space-y-4">
      <h2 className="text-lg font-semibold">Findings, summary &amp; report</h2>
      {msg && <p className="break-all text-sm text-gray-600">{msg}</p>}

      {/* Findings */}
      <Card>
        <h3 className="mb-3 font-medium">Findings</h3>
        <div className="mb-3 space-y-2">
          {(findings ?? []).map((f) => (
            <div key={f.id} className="flex items-center justify-between rounded-md border border-gray-100 p-2">
              <div>
                <div className="text-sm font-medium">{f.title}</div>
                {f.recommended_action && <div className="text-xs text-gray-500">{f.recommended_action}</div>}
              </div>
              <Badge tone={f.severity}>{f.severity}</Badge>
            </div>
          ))}
          {findings && findings.length === 0 && <p className="text-sm text-gray-500">No findings yet.</p>}
        </div>
        <form
          onSubmit={(e) => {
            e.preventDefault();
            addFinding.mutate();
          }}
          className="grid gap-2 md:grid-cols-3"
        >
          <Input placeholder="Finding title" value={finding.title} onChange={(e) => setFinding({ ...finding, title: e.target.value })} required />
          <select
            value={finding.severity}
            onChange={(e) => setFinding({ ...finding, severity: e.target.value })}
            className="rounded-md border border-gray-300 px-3 py-2 text-sm capitalize"
          >
            {SEVERITIES.map((s) => (
              <option key={s} value={s}>{s}</option>
            ))}
          </select>
          <Button type="submit" disabled={addFinding.isPending}>Add finding</Button>
          <Input
            className="md:col-span-3"
            placeholder="Recommended action"
            value={finding.recommended_action}
            onChange={(e) => setFinding({ ...finding, recommended_action: e.target.value })}
          />
        </form>
      </Card>

      {/* AI summary */}
      <Card>
        <div className="mb-3 flex items-center justify-between">
          <h3 className="font-medium">AI draft summary</h3>
          <Button variant="secondary" onClick={() => genSummary.mutate()} disabled={genSummary.isPending}>
            {genSummary.isPending ? "Generating…" : "Generate"}
          </Button>
        </div>
        {ai ? (
          <div>
            <Label>Draft (review before use)</Label>
            <p className="rounded-md bg-gray-50 p-3 text-sm text-gray-700">{ai.output_json.summary}</p>
            <div className="mt-2 flex items-center gap-2">
              {ai.accepted ? (
                <Badge tone="low">Accepted</Badge>
              ) : (
                <Button onClick={() => acceptSummary.mutate()} disabled={acceptSummary.isPending}>Accept draft</Button>
              )}
              <span className="text-xs text-gray-400">model: {ai.model_name}</span>
            </div>
          </div>
        ) : (
          <p className="text-sm text-gray-500">No summary generated yet.</p>
        )}
      </Card>

      {/* Reports */}
      <Card>
        <div className="mb-3 flex items-center justify-between">
          <h3 className="font-medium">Report</h3>
          <Button variant="secondary" onClick={() => genReport.mutate()} disabled={genReport.isPending}>
            {genReport.isPending ? "Generating…" : "Generate PDF"}
          </Button>
        </div>
        <div className="space-y-2">
          {(reports ?? []).map((r) => (
            <div key={r.id} className="flex items-center justify-between gap-2 rounded-md border border-gray-100 p-2">
              <div className="text-sm">
                v{r.version} · <span className="capitalize">{r.status}</span>
                {r.reviewed_at && <span className="ml-2 font-medium text-emerald-600">✓ reviewed</span>}
              </div>
              <div className="flex items-center gap-2">
                {r.pdf_url && (r.status === "ready" || r.status === "published") && (
                  <a
                    href={r.pdf_url}
                    target="_blank"
                    rel="noreferrer"
                    onClick={() => reviewReport.mutate(r.id)}
                    className="rounded-lg border border-gray-200 px-2.5 py-1.5 text-sm text-gray-700 transition hover:border-brand hover:text-brand"
                  >
                    Review PDF
                  </a>
                )}
                {r.status === "failed" && (
                  <Button variant="secondary" onClick={() => genReport.mutate()} disabled={genReport.isPending}>
                    {genReport.isPending ? "Retrying…" : "Retry"}
                  </Button>
                )}
                {r.status === "published" && <Badge tone="low">sent</Badge>}
              </div>
            </div>
          ))}
          {reports && reports.length === 0 && <p className="text-sm text-gray-500">No reports yet.</p>}
        </div>
      </Card>
    </div>
  );
}
