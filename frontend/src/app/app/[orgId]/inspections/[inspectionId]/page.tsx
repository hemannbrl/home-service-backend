"use client";

import { useEffect, useMemo, useState } from "react";
import { useParams, useRouter } from "next/navigation";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { endpoints } from "@/lib/endpoints";
import { inspectionStatusLabel, inspectionStatusTone } from "@/lib/inspection-status";
import { toApiError } from "@/lib/api";
import Link from "next/link";
import { Send, Check, CheckCircle2, MessageSquare, Clock, Wrench, FileSignature, Star, Share2 } from "lucide-react";
import { Badge, Button, Card, Field, Input, Modal } from "@/components/ui";
import { Callout } from "@/components/callout";
import { useToast } from "@/components/toast";
import type { InspectionDetail, TemplateField } from "@/lib/types";
import { FieldControl } from "./FieldControl";
import { ReviewPanel } from "./ReviewPanel";
import { QuotePanel } from "./QuotePanel";

const STAGE_GUIDANCE: Record<string, string> = {
  draft: "Fill each section below (answers save as you go) and add findings. Generate a PDF preview any time, then Send to client when you're ready.",
  scheduled: "Fill each section below (answers save as you go) and add findings. Generate a PDF preview any time, then Send to client when you're ready.",
  in_progress: "Fill the template and add findings on this screen — answers save automatically. Generate a PDF to preview the report, add an AI summary, then Send to client when done.",
  submitted: "Answers and findings are captured. Generate a PDF to preview, add an AI summary, then Send to client.",
  under_review: "Review the answers and findings, generate a PDF, optionally add an AI summary, then Send to client.",
  approved: "Ready to send. Generate a fresh PDF if you changed anything, then Send to client.",
  published: "Published. The customer can now view their report via the secure link.",
  cancelled: "This inspection was cancelled.",
};

function isVisible(field: TemplateField, values: Record<string, unknown>): boolean {
  if (!field.visible_when) return true;
  return values[field.visible_when.field] === field.visible_when.equals;
}

const EDITABLE = new Set(["draft", "scheduled", "in_progress"]);

export default function InspectionExecutionPage() {
  const { orgId, inspectionId } = useParams<{ orgId: string; inspectionId: string }>();
  const qc = useQueryClient();
  const [values, setValues] = useState<Record<string, unknown>>({});
  const [saveState, setSaveState] = useState<"idle" | "saving" | "saved">("idle");
  const [error, setError] = useState<string | null>(null);

  const { data: inspection } = useQuery({
    queryKey: ["inspection", orgId, inspectionId],
    queryFn: () => endpoints.getInspection(orgId, inspectionId),
  });

  // Send-to-client is gated on the inspector having reviewed the latest PDF —
  // persisted server-side (report.reviewed_at), so it survives refresh and can't
  // be bypassed via the UI.
  const { data: reports } = useQuery({
    queryKey: ["reports", orgId, inspectionId],
    queryFn: () => endpoints.listReports(orgId, inspectionId),
  });
  const latestReport = (reports ?? []).find((r) => r.status === "ready" || r.status === "published");
  const sendUnlocked = !!latestReport && latestReport.reviewed_at != null;

  useEffect(() => {
    if (inspection) {
      const map: Record<string, unknown> = {};
      for (const r of inspection.responses) map[r.field_key] = r.value_json;
      // eslint-disable-next-line react-hooks/set-state-in-effect -- intentional guarded one-shot / server-state sync
      setValues(map);
    }
  }, [inspection]);

  const editable = inspection ? EDITABLE.has(inspection.status) : false;

  const save = useMutation({
    mutationFn: (payload: { field_key: string; value: unknown }) =>
      endpoints.saveResponse(orgId, inspectionId, payload),
    onMutate: () => { setSaveState("saving"); setError(null); },
    onSuccess: () => setSaveState("saved"),
    onError: (e) => setError(toApiError(e).detail),
  });

  const action = useMutation({
    mutationFn: (name: string) => endpoints.transition(orgId, inspectionId, name),
    onMutate: () => setError(null),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["inspection", orgId, inspectionId] }),
    onError: (e) => setError(toApiError(e).detail),
  });

  function onField(field: TemplateField, value: unknown) {
    setValues((v) => ({ ...v, [field.key]: value }));
    save.mutate({ field_key: field.key, value });
  }

  const progress = useMemo(() => {
    if (!inspection) return { done: 0, total: 0 };
    let done = 0;
    let total = 0;
    for (const section of inspection.schema.sections) {
      for (const field of section.fields) {
        if (!field.required || !isVisible(field, values)) continue;
        total += 1;
        const v = values[field.key];
        if (v !== undefined && v !== null && v !== "" && !(Array.isArray(v) && v.length === 0)) done += 1;
      }
    }
    return { done, total };
  }, [inspection, values]);

  if (!inspection) return <p className="text-gray-400">Loading…</p>;

  return (
    <div className="mx-auto max-w-2xl">
      {/* Sticky header: customer/property, progress, save status, submit */}
      <div className="sticky top-0 z-10 -mx-4 mb-4 border-b border-gray-200 bg-gray-50 px-4 py-3">
        <div className="flex items-center justify-between">
          <div>
            <div className="font-semibold">{inspection.reference}</div>
            <div className="text-xs text-gray-500">
              {progress.done}/{progress.total} required complete
            </div>
          </div>
          <div className="flex items-center gap-2">
            <span className="text-xs text-gray-400">
              {saveState === "saving" ? "Saving…" : saveState === "saved" ? "Saved" : ""}
            </span>
            <Badge tone={inspectionStatusTone(inspection.status)}>{inspectionStatusLabel(inspection.status)}</Badge>
          </div>
        </div>
        <div className="mt-2 h-1.5 w-full rounded bg-gray-200">
          <div
            className="h-1.5 rounded bg-brand transition-all"
            style={{ width: progress.total ? `${(progress.done / progress.total) * 100}%` : "0%" }}
          />
        </div>
      </div>

      {STAGE_GUIDANCE[inspection.status] && (
        <Callout className="mb-4">{STAGE_GUIDANCE[inspection.status]}</Callout>
      )}

      <AgreementBar orgId={orgId} inspectionId={inspectionId} />

      {error && <p className="mb-3 text-sm text-red-600">{error}</p>}

      <div className="space-y-4">
        {inspection.schema.sections.map((section) => (
          <Card key={section.key}>
            <h2 className="mb-3 font-semibold">{section.title}</h2>
            <div className="space-y-4">
              {section.fields.filter((f) => isVisible(f, values)).map((field) => (
                <div key={field.key}>
                  <label className="mb-1 block text-sm font-medium text-gray-700">
                    {field.label}
                    {field.required && <span className="ml-1 text-red-500">*</span>}
                  </label>
                  <FieldControl
                    orgId={orgId}
                    inspectionId={inspectionId}
                    field={field}
                    value={values[field.key]}
                    disabled={!editable}
                    onChange={(v) => onField(field, v)}
                  />
                </div>
              ))}
            </div>
          </Card>
        ))}
      </div>

      {/* Two deliverables, clearly separated: the report (findings → PDF) and the
          quote (line items → priced follow-up). Both editable until sent. */}
      {inspection.status !== "cancelled" && (
        <>
          <ReviewPanel orgId={orgId} inspectionId={inspectionId} locked={inspection.status === "published"} />
          {/* The quote runs on its own lifecycle (editable while it's a draft), so
              the inspector can still build & send it after the report has gone out. */}
          <QuotePanel
            orgId={orgId}
            inspectionId={inspectionId}
            customerId={inspection.customer}
            locked={false}
          />
        </>
      )}

      <ActionBar inspection={inspection} orgId={orgId} onAction={(n) => action.mutate(n)} busy={action.isPending} sendUnlocked={sendUnlocked} />

      {inspection.status === "published" && (
        <ClientActivity orgId={orgId} inspectionId={inspectionId} />
      )}
    </div>
  );
}

function ActionBar({
  inspection,
  orgId,
  onAction,
  busy,
  sendUnlocked,
}: {
  inspection: InspectionDetail;
  orgId: string;
  onAction: (name: string) => void;
  busy: boolean;
  sendUnlocked: boolean;
}) {
  const { status } = inspection;

  if (status === "published") {
    return (
      <Callout tone="info" className="mt-6">
        Report sent to the homeowner. Finish the <strong>quote</strong> in the Quote section above, then send it for
        approval. See the email &amp; report link in{" "}
        <Link href={`/app/${orgId}/activity`} className="font-medium underline">
          Activity
        </Link>
        .
      </Callout>
    );
  }
  if (status === "cancelled") return null;

  return (
    <div className="mt-6">
      <div className="flex flex-wrap items-center gap-3">
        <Button
          size="lg"
          onClick={() => onAction("send")}
          loading={busy}
          disabled={!sendUnlocked}
          title={sendUnlocked ? undefined : "Generate and review a PDF first"}
        >
          <Send className="h-4 w-4" /> Send to client
        </Button>
        <SaveButton orgId={orgId} disabled={busy} />
      </div>
      {!sendUnlocked && (
        <p className="mt-2 text-sm text-amber-700">
          🔒 Generate a PDF and review it (above) to unlock <strong>Send to client</strong>.
        </p>
      )}
      <p className="mt-2 text-sm text-gray-500">
        <strong>Save</strong> keeps your progress so you can finish later. <strong>Send to client</strong> finalizes the
        inspection and emails the <strong>report</strong> to the homeowner. The <strong>quote</strong> is separate —
        build and send it from the Quote section above (before or after sending the report).
      </p>
    </div>
  );
}

function ShareAgentButton({ orgId, reportId }: { orgId: string; reportId: string }) {
  const toast = useToast();
  const qc = useQueryClient();
  const [open, setOpen] = useState(false);
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const { data: shares } = useQuery({ queryKey: ["report-shares", orgId, reportId], queryFn: () => endpoints.listReportShares(orgId, reportId) });
  const share = useMutation({
    mutationFn: () => endpoints.shareReport(orgId, reportId, { name, email }),
    onSuccess: () => { setEmail(""); setName(""); qc.invalidateQueries({ queryKey: ["report-shares", orgId, reportId] }); toast.notify("Report shared with the agent", "success"); },
    onError: (e) => toast.notify(toApiError(e).detail, "error"),
  });
  return (
    <>
      <Button size="sm" variant="secondary" onClick={() => setOpen(true)}>
        <Share2 className="h-3.5 w-3.5" /> Share with agent{shares && shares.length > 0 ? ` (${shares.length})` : ""}
      </Button>
      <Modal open={open} onClose={() => setOpen(false)} title="Share report with an agent">
        <form onSubmit={(e) => { e.preventDefault(); if (email) share.mutate(); }} className="space-y-3">
          <Field label="Agent name (optional)"><Input value={name} onChange={(e) => setName(e.target.value)} /></Field>
          <Field label="Agent email"><Input type="email" value={email} onChange={(e) => setEmail(e.target.value)} required placeholder="agent@realty.com" /></Field>
          <p className="text-xs text-gray-500">They get their own secure link and can build a repair request list — your homeowner&apos;s link is unaffected.</p>
          {shares && shares.length > 0 && (
            <div className="rounded-lg bg-gray-50 p-2 text-xs text-gray-500">Shared with: {shares.map((s) => s.email).join(", ")}</div>
          )}
          <div className="flex justify-end gap-2">
            <Button type="button" variant="secondary" onClick={() => setOpen(false)}>Close</Button>
            <Button type="submit" loading={share.isPending} disabled={!email}>Share</Button>
          </div>
        </form>
      </Modal>
    </>
  );
}

function RequestReviewButton({ orgId, inspectionId }: { orgId: string; inspectionId: string }) {
  const toast = useToast();
  const req = useMutation({
    mutationFn: () => endpoints.requestReview(orgId, inspectionId),
    onSuccess: () => toast.notify("Review request sent to the customer", "success"),
  });
  return (
    <Button size="sm" variant="secondary" onClick={() => req.mutate()} loading={req.isPending}>
      <Star className="h-3.5 w-3.5" /> Request review
    </Button>
  );
}

function AgreementBar({ orgId, inspectionId }: { orgId: string; inspectionId: string }) {
  const qc = useQueryClient();
  const toast = useToast();
  const { data } = useQuery({
    queryKey: ["agreement", orgId, inspectionId],
    queryFn: () => endpoints.getAgreement(orgId, inspectionId),
  });
  const send = useMutation({
    mutationFn: () => endpoints.sendAgreement(orgId, inspectionId),
    onSuccess: () => { qc.invalidateQueries({ queryKey: ["agreement", orgId, inspectionId] }); toast.notify("Agreement sent to the customer", "success"); },
  });
  if (!data) return null;

  return (
    <div className="mb-4 flex flex-wrap items-center justify-between gap-2 rounded-xl border border-gray-200 bg-white px-4 py-3">
      <div className="flex items-center gap-2 text-sm">
        <FileSignature className="h-4 w-4 text-brand" />
        {data.exists && data.signed ? (
          <span className="text-emerald-700">Agreement signed by <strong>{data.signer_name}</strong></span>
        ) : data.exists ? (
          <span className="text-gray-500">Agreement sent — awaiting signature</span>
        ) : (
          <span className="text-gray-500">Service agreement not sent yet</span>
        )}
      </div>
      {!(data.exists && data.signed) && (
        <Button size="sm" variant="secondary" onClick={() => send.mutate()} loading={send.isPending}>
          {data.exists ? "Resend agreement" : "Send agreement"}
        </Button>
      )}
    </div>
  );
}

function SaveButton({ orgId, disabled }: { orgId: string; disabled: boolean }) {
  const router = useRouter();
  const toast = useToast();
  // Answers already persist automatically as they're entered, so "Save" just
  // confirms and returns to the list without finalizing/sending.
  return (
    <Button
      size="lg"
      variant="secondary"
      disabled={disabled}
      onClick={() => {
        toast.notify("Progress saved", "success");
        router.push(`/app/${orgId}/inspections`);
      }}
    >
      <Check className="h-4 w-4" /> Save
    </Button>
  );
}

// After sending, show what the homeowner did on their report link: whether they
// confirmed receipt, and any messages/questions they left.
function ClientActivity({ orgId, inspectionId }: { orgId: string; inspectionId: string }) {
  const { data: reports } = useQuery({
    queryKey: ["reports", orgId, inspectionId],
    queryFn: () => endpoints.listReports(orgId, inspectionId),
    refetchInterval: 10000, // pick up confirmations/messages as they arrive
  });

  // Latest published report carries the client's activity.
  const report = (reports ?? []).find((r) => r.status === "published") ?? (reports ?? [])[0];
  if (!report) return null;

  const confirmed = report.receipt_confirmed_at;
  const comments = report.comments ?? [];
  const repairs = report.repair_items ?? [];
  const actionLabel: Record<string, string> = { repair: "Repair", replace: "Replace", credit: "Credit", info: "More info" };
  const fmt = (iso: string) =>
    new Date(iso).toLocaleString(undefined, { month: "short", day: "numeric", hour: "2-digit", minute: "2-digit" });

  return (
    <Card className="mt-6">
      <div className="mb-3 flex items-center justify-between gap-2">
        <h2 className="font-semibold">From the client</h2>
        <div className="flex items-center gap-2">
          <ShareAgentButton orgId={orgId} reportId={report.id} />
          <RequestReviewButton orgId={orgId} inspectionId={inspectionId} />
        </div>
      </div>

      {repairs.length > 0 && (
        <div className="mb-4">
          <div className="mb-2 flex items-center gap-2 text-sm font-medium text-gray-700">
            <Wrench className="h-4 w-4 text-brand" /> Repair request list ({repairs.length})
          </div>
          <div className="divide-y divide-gray-100 rounded-lg border border-gray-100">
            {repairs.map((r) => (
              <div key={r.id} className="flex items-center justify-between gap-3 px-3 py-2 text-sm">
                <span className="min-w-0 truncate text-gray-800">{r.title}</span>
                <Badge tone="info">{actionLabel[r.action] ?? r.action}</Badge>
              </div>
            ))}
          </div>
        </div>
      )}

      <div className="mb-4 flex items-center gap-2 text-sm">
        {confirmed ? (
          <>
            <CheckCircle2 className="h-4 w-4 text-emerald-600" />
            <span className="text-gray-700">Receipt confirmed · {fmt(confirmed)}</span>
          </>
        ) : (
          <>
            <Clock className="h-4 w-4 text-gray-400" />
            <span className="text-gray-500">Report sent — homeowner hasn&apos;t confirmed receipt yet.</span>
          </>
        )}
      </div>

      <div className="flex items-center gap-2 text-sm font-medium text-gray-700">
        <MessageSquare className="h-4 w-4 text-brand" /> Messages
      </div>
      {comments.length === 0 ? (
        <p className="mt-1 text-sm text-gray-500">No messages from the homeowner yet.</p>
      ) : (
        <ul className="mt-2 space-y-2">
          {comments.map((c) => (
            <li key={c.id} className="rounded-lg bg-gray-50 p-3">
              <div className="text-sm text-gray-800">{c.body}</div>
              <div className="mt-1 text-xs text-gray-400">
                {c.author_name || "Homeowner"} · {fmt(c.created_at)}
              </div>
            </li>
          ))}
        </ul>
      )}
    </Card>
  );
}
