"use client";

import { useEffect, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { endpoints } from "@/lib/endpoints";
import { toApiError } from "@/lib/api";
import {
  enqueueCapture,
  isOnline,
  listCaptures,
  newCaptureKey,
  removeCapture,
  subscribe,
  type QueuedCapture,
} from "@/lib/capture-queue";
import { Badge, Button, Card, Input, Label } from "@/components/ui";
import type { AIRequest, Finding } from "@/lib/types";

const SEVERITIES = ["info", "low", "medium", "high", "critical"];

export function ReviewPanel({
  orgId,
  inspectionId,
  locked = false,
}: {
  orgId: string;
  inspectionId: string;
  locked?: boolean;
}) {
  const qc = useQueryClient();
  const [finding, setFinding] = useState({ title: "", severity: "medium", recommended_action: "" });
  const [ai, setAi] = useState<AIRequest | null>(null);
  const [msg, setMsg] = useState<string | null>(null);
  const [note, setNote] = useState("");
  const [draft, setDraft] = useState<AIRequest | null>(null);
  const [queued, setQueued] = useState<QueuedCapture[]>([]);
  const [narrative, setNarrative] = useState<AIRequest | null>(null);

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

  const genNarrative = useMutation({
    mutationFn: () => endpoints.homeownerNarrative(orgId, inspectionId),
    onSuccess: (r) => setNarrative(r),
    onError: (e) => setMsg(toApiError(e).detail),
  });

  // Polish the current manual finding draft (title + recommended action) in place.
  const polishFinding = useMutation({
    mutationFn: () => endpoints.rewriteFinding(orgId, inspectionId, finding.title, finding.recommended_action),
    onSuccess: (r) =>
      setFinding((f) => ({
        ...f,
        title: r.output_json.title ?? f.title,
        recommended_action: r.output_json.recommended_action ?? f.recommended_action,
      })),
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

  const draftFinding = useMutation({
    mutationFn: (vars: { note: string; key: string }) =>
      endpoints.draftFinding(orgId, inspectionId, vars.note, vars.key),
    onSuccess: (r, vars) => {
      setDraft(r);
      removeCapture(vars.key); // clears it from the offline queue if it came from there
    },
    onError: (e, vars) => {
      const err = toApiError(e);
      if (err.status === 0) {
        // Lost signal mid-request — keep the note in the local queue to retry later.
        enqueueCapture({
          key: vars.key,
          orgId,
          inspectionId,
          note: vars.note,
          createdAt: Date.now(),
        });
        setQueued(listCaptures(inspectionId));
      } else {
        setMsg(err.detail);
      }
    },
  });

  const photoFinding = useMutation({
    mutationFn: (imageB64: string) => endpoints.photoFinding(orgId, inspectionId, imageB64),
    onSuccess: (r) => setDraft(r),
    onError: (e) => setMsg(toApiError(e).detail),
  });

  function onPhoto(e: React.ChangeEvent<HTMLInputElement>) {
    const file = e.target.files?.[0];
    e.target.value = ""; // allow re-selecting the same file
    if (!file || locked) return;
    const reader = new FileReader();
    reader.onload = () => {
      const b64 = String(reader.result).split(",")[1] ?? "";
      if (b64) photoFinding.mutate(b64);
    };
    reader.readAsDataURL(file);
  }

  // Keep the queued list in sync, and refresh it when connectivity returns.
  useEffect(() => {
    const refresh = () => setQueued(listCaptures(inspectionId));
    refresh();
    const unsub = subscribe(refresh);
    window.addEventListener("online", refresh);
    return () => {
      unsub();
      window.removeEventListener("online", refresh);
    };
  }, [inspectionId]);

  // Drain the offline queue one capture at a time into the review card: only when
  // online, nothing pending, and no draft already awaiting the inspector.
  useEffect(() => {
    if (!locked && isOnline() && queued.length > 0 && !draft && !draftFinding.isPending) {
      draftFinding.mutate({ note: queued[0].note, key: queued[0].key });
    }
  }, [queued, draft, locked]); // eslint-disable-line react-hooks/exhaustive-deps

  function capture() {
    if (locked) return;
    const trimmed = note.trim();
    if (!trimmed) return;
    const key = newCaptureKey();
    if (!isOnline()) {
      enqueueCapture({ key, orgId, inspectionId, note: trimmed, createdAt: Date.now() });
      setQueued(listCaptures(inspectionId));
    } else {
      draftFinding.mutate({ note: trimmed, key });
    }
    setNote("");
  }

  const confirmDraft = useMutation({
    mutationFn: () => endpoints.confirmFindingDraft(orgId, draft!.id),
    onSuccess: () => {
      setDraft(null);
      setNote("");
      qc.invalidateQueries({ queryKey: ["findings", orgId, inspectionId] });
    },
    onError: (e) => setMsg(toApiError(e).detail),
  });

  return (
    <div className="mt-8 space-y-4">
      <div>
        <h2 className="text-lg font-semibold">Inspection report</h2>
        <p className="text-sm text-gray-500">
          Findings and summary here go into the <strong>report PDF</strong> the homeowner receives.
        </p>
      </div>
      {msg && <p className="break-all text-sm text-gray-600">{msg}</p>}

      {/* Findings */}
      <Card>
        <h3 className="mb-3 font-medium">Findings</h3>

        {/* AI quick-capture: a field note → a drafted finding the inspector confirms */}
        <div className="mb-4 rounded-lg border border-dashed border-brand/40 bg-brand/5 p-3">
          <Label>Quick capture — dictate or type a note, get a drafted finding</Label>
          <div className="mt-1 flex gap-2">
            <Input
              placeholder="e.g. cracked shingles on south slope, needs repair soon"
              value={note}
              onChange={(e) => setNote(e.target.value)}
              disabled={locked}
              onKeyDown={(e) => {
                if (e.key === "Enter" && note.trim()) capture();
              }}
            />
            <Button
              variant="secondary"
              onClick={capture}
              disabled={!note.trim() || draftFinding.isPending || locked}
            >
              {draftFinding.isPending ? "Drafting…" : isOnline() ? "✨ Draft" : "Queue"}
            </Button>
            <label
              className={`inline-flex shrink-0 cursor-pointer items-center justify-center whitespace-nowrap rounded-lg border border-gray-200 px-3 py-2 text-sm text-gray-700 transition hover:border-brand hover:text-brand ${locked ? "pointer-events-none opacity-50" : ""}`}
              title="Draft a finding from a photo"
            >
              {photoFinding.isPending ? "Reading…" : "📷 Photo"}
              <input type="file" accept="image/*" capture="environment" className="hidden" onChange={onPhoto} disabled={locked} />
            </label>
          </div>
          {queued.length > 0 && (
            <div className="mt-2 rounded-md border border-amber-200 bg-amber-50 px-2.5 py-1.5 text-xs text-amber-800">
              {queued.length} note{queued.length === 1 ? "" : "s"} queued
              {isOnline() ? " — syncing…" : " (offline — will sync when you reconnect)"}
              <ul className="mt-0.5 space-y-0.5 text-amber-700/80">
                {queued.map((c) => (
                  <li key={c.key} className="truncate">• {c.note}</li>
                ))}
              </ul>
            </div>
          )}
          {draft && (
            <div className="mt-3 rounded-md border border-gray-200 bg-white p-3">
              <div className="flex items-center justify-between gap-2">
                <div className="text-sm font-medium">{draft.output_json.title}</div>
                {draft.output_json.severity && (
                  <Badge tone={draft.output_json.severity}>{draft.output_json.severity}</Badge>
                )}
              </div>
              {draft.output_json.recommended_action && (
                <div className="mt-1 text-xs text-gray-500">{draft.output_json.recommended_action}</div>
              )}
              <div className="mt-2 flex gap-2">
                <Button onClick={() => confirmDraft.mutate()} disabled={confirmDraft.isPending}>
                  {confirmDraft.isPending ? "Adding…" : "Add to inspection"}
                </Button>
                <Button variant="secondary" onClick={() => setDraft(null)}>Discard</Button>
              </div>
              <p className="mt-1.5 text-[11px] text-gray-400">AI draft — review before adding.</p>
            </div>
          )}
        </div>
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
          <Button type="submit" disabled={addFinding.isPending || locked}>Add finding</Button>
          <Input
            className="md:col-span-3"
            placeholder="Recommended action"
            value={finding.recommended_action}
            onChange={(e) => setFinding({ ...finding, recommended_action: e.target.value })}
          />
          <Button
            type="button"
            variant="secondary"
            className="md:col-span-3"
            onClick={() => polishFinding.mutate()}
            disabled={!finding.title.trim() || polishFinding.isPending || locked}
          >
            {polishFinding.isPending ? "Polishing…" : "✨ Polish wording"}
          </Button>
        </form>
      </Card>

      {/* Homeowner-friendly narrative */}
      <Card>
        <div className="mb-3 flex items-center justify-between">
          <h3 className="font-medium">Homeowner summary</h3>
          <Button variant="secondary" onClick={() => genNarrative.mutate()} disabled={genNarrative.isPending}>
            {genNarrative.isPending ? "Generating…" : "Generate"}
          </Button>
        </div>
        {narrative ? (
          <div className="space-y-2">
            <p className="rounded-md bg-gray-50 p-3 text-sm text-gray-700">{narrative.output_json.narrative}</p>
            {(narrative.output_json.whats_urgent?.length ?? 0) > 0 && (
              <div>
                <Label>What&apos;s urgent</Label>
                <ul className="mt-1 list-disc pl-5 text-sm text-gray-700">
                  {narrative.output_json.whats_urgent!.map((u, i) => <li key={i}>{u}</li>)}
                </ul>
              </div>
            )}
            <p className="text-[11px] text-gray-400">Plain-language draft for the homeowner — review before sharing.</p>
          </div>
        ) : (
          <p className="text-sm text-gray-500">Generate a plain-language summary for the homeowner.</p>
        )}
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
