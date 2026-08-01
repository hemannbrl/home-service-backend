"use client";

import { useMemo, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { RefreshCw, Trash2 } from "lucide-react";
import { endpoints } from "@/lib/endpoints";
import { toApiError } from "@/lib/api";
import { Button, Card, Field, Input, Select } from "@/components/ui";
import { useToast } from "@/components/toast";

const CADENCES = [["monthly", "Monthly"], ["quarterly", "Quarterly"], ["semiannual", "Every 6 months"], ["yearly", "Yearly"]];
const CAD_LABEL = Object.fromEntries(CADENCES);

export function ServicePlansCard({ orgId, customerId }: { orgId: string; customerId: string }) {
  const qc = useQueryClient();
  const toast = useToast();
  const [property, setProperty] = useState("");
  const [templateId, setTemplateId] = useState("");
  const [cadence, setCadence] = useState("quarterly");
  const [start, setStart] = useState("");

  const plans = useQuery({ queryKey: ["service-plans", orgId, customerId], queryFn: () => endpoints.listServicePlans(orgId, customerId) });
  const properties = useQuery({ queryKey: ["properties", orgId, "cust", customerId], queryFn: () => endpoints.listProperties(orgId, undefined, customerId) });
  const templates = useQuery({ queryKey: ["templates", orgId], queryFn: () => endpoints.listTemplates(orgId) });

  const publishedVersion = useMemo(() => {
    const t = templates.data?.find((t) => t.id === templateId);
    return (t?.versions ?? []).filter((v) => v.status === "published").sort((a, b) => b.version_number - a.version_number)[0];
  }, [templates.data, templateId]);

  const create = useMutation({
    mutationFn: () => endpoints.createServicePlan(orgId, {
      customer: customerId, property: property || undefined,
      template_version: publishedVersion?.id, cadence, next_visit_at: new Date(start).toISOString(),
    }),
    onSuccess: () => { setStart(""); qc.invalidateQueries({ queryKey: ["service-plans", orgId, customerId] }); toast.notify("Service plan created", "success"); },
    onError: (e) => toast.notify(toApiError(e).detail, "error"),
  });
  const cancel = useMutation({
    mutationFn: (id: string) => endpoints.cancelServicePlan(orgId, id),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["service-plans", orgId, customerId] }),
  });

  const active = (plans.data ?? []).filter((p) => p.active);

  return (
    <Card>
      <h2 className="mb-1 flex items-center gap-2 font-semibold"><RefreshCw className="h-4 w-4 text-brand" /> Service plans</h2>
      <p className="mb-3 text-sm text-gray-500">Recurring maintenance — visits auto-schedule on the cadence.</p>

      {active.length > 0 && (
        <div className="mb-4 divide-y divide-gray-100 rounded-lg border border-gray-100">
          {active.map((p) => (
            <div key={p.id} className="flex items-center justify-between px-3 py-2 text-sm">
              <span className="text-gray-800">{CAD_LABEL[p.cadence] ?? p.cadence} · next {new Date(p.next_visit_at).toLocaleDateString()}</span>
              <button onClick={() => cancel.mutate(p.id)} className="rounded p-1.5 text-gray-400 hover:text-red-600"><Trash2 className="h-4 w-4" /></button>
            </div>
          ))}
        </div>
      )}

      <form onSubmit={(e) => { e.preventDefault(); if (start) create.mutate(); }} className="grid gap-2 sm:grid-cols-2">
        <Field label="Property"><Select value={property} onChange={(e) => setProperty(e.target.value)}><option value="">Select…</option>{(properties.data ?? []).map((p) => <option key={p.id} value={p.id}>{p.full_address}</option>)}</Select></Field>
        <Field label="Template"><Select value={templateId} onChange={(e) => setTemplateId(e.target.value)}><option value="">Select…</option>{(templates.data ?? []).map((t) => <option key={t.id} value={t.id}>{t.name}</option>)}</Select></Field>
        <Field label="Cadence"><Select value={cadence} onChange={(e) => setCadence(e.target.value)}>{CADENCES.map(([v, l]) => <option key={v} value={v}>{l}</option>)}</Select></Field>
        <Field label="First visit"><Input type="datetime-local" value={start} onChange={(e) => setStart(e.target.value)} required /></Field>
        <Button type="submit" className="sm:col-span-2" loading={create.isPending} disabled={!start || !property || !publishedVersion}>Create plan</Button>
      </form>
    </Card>
  );
}
