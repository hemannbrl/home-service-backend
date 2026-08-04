"use client";

import { useMemo, useState } from "react";
import Link from "next/link";
import { useParams, useRouter } from "next/navigation";
import { useMutation, useQuery } from "@tanstack/react-query";
import { Mail, Phone, Home, ClipboardCheck, ReceiptText, Plus, ArrowRight, ArrowLeft } from "lucide-react";
import { endpoints } from "@/lib/endpoints";
import { inspectionStatusLabel, inspectionStatusTone } from "@/lib/inspection-status";
import { toApiError } from "@/lib/api";
import { Badge, Button, Card, Field, PageHeader, Select, Skeleton } from "@/components/ui";
import { Callout } from "@/components/callout";
import { useToast } from "@/components/toast";
import { quoteStatusLabel } from "@/lib/quote-status";
import { ServicePlansCard } from "@/components/service-plans-card";

export default function CustomerHubPage() {
  const { orgId, customerId } = useParams<{ orgId: string; customerId: string }>();
  const router = useRouter();
  const toast = useToast();
  const [property, setProperty] = useState("");
  const [templateId, setTemplateId] = useState("");

  const customer = useQuery({ queryKey: ["customer", orgId, customerId], queryFn: () => endpoints.getCustomer(orgId, customerId) });
  const properties = useQuery({ queryKey: ["properties", orgId, "cust", customerId], queryFn: () => endpoints.listProperties(orgId, undefined, customerId) });
  const inspections = useQuery({ queryKey: ["inspections", orgId, "cust", customerId], queryFn: () => endpoints.listInspections(orgId, { customer: customerId }) });
  const quotes = useQuery({ queryKey: ["quotes", orgId, "cust", customerId], queryFn: () => endpoints.listQuotes(orgId, customerId) });
  const templates = useQuery({ queryKey: ["templates", orgId], queryFn: () => endpoints.listTemplates(orgId) });
  const intakes = useQuery({ queryKey: ["intake-requests", orgId], queryFn: () => endpoints.listIntakeRequests(orgId) });
  const requestedVisit = (intakes.data ?? []).find((i) => i.customer === customerId && i.preferred_at)?.preferred_at;

  const publishedVersion = useMemo(() => {
    const t = templates.data?.find((t) => t.id === templateId);
    return (t?.versions ?? []).filter((v) => v.status === "published").sort((a, b) => b.version_number - a.version_number)[0];
  }, [templates.data, templateId]);

  const start = useMutation({
    mutationFn: () => endpoints.createInspection(orgId, { property, template_version: publishedVersion!.id, customer: customerId }),
    onSuccess: (insp) => router.push(`/app/${orgId}/inspections/${insp.id}`),
    onError: (e) => toast.notify(toApiError(e).detail, "error"),
  });

  const c = customer.data;
  const props = properties.data ?? [];
  // default the property select to the first one
  const propValue = property || props[0]?.id || "";

  return (
    <div>
      <Link href={`/app/${orgId}/customers`} className="mb-3 inline-flex items-center gap-1 text-sm text-gray-500 hover:text-gray-800">
        <ArrowLeft className="h-4 w-4" /> Customers
      </Link>
      {customer.isLoading ? (
        <Skeleton className="mb-6 h-8 w-64" />
      ) : (
        <PageHeader
          title={c?.name ?? "Customer"}
          subtitle={[c?.email, c?.phone].filter(Boolean).join(" · ") || "No contact details"}
        />
      )}

      {requestedVisit && (
        <Callout tone="info" className="mb-5">
          📅 This homeowner requested a visit around{" "}
          <strong>{new Date(requestedVisit).toLocaleString(undefined, { weekday: "short", month: "short", day: "numeric", hour: "numeric", minute: "2-digit" })}</strong>.
          Start an inspection below, then schedule it for that time.
        </Callout>
      )}

      <div className="grid gap-6 lg:grid-cols-3">
        <div className="space-y-6 lg:col-span-2">
          {/* Inspections */}
          <div>
            <h2 className="mb-2 flex items-center gap-2 font-semibold"><ClipboardCheck className="h-4 w-4 text-brand" /> Inspections</h2>
            {inspections.isLoading ? (
              <Skeleton className="h-16 w-full" />
            ) : (inspections.data ?? []).length === 0 ? (
              <Card className="text-sm text-gray-500">No inspections yet — start one on the right.</Card>
            ) : (
              <Card className="divide-y divide-gray-100 p-0">
                {inspections.data!.map((i) => (
                  <Link key={i.id} href={`/app/${orgId}/inspections/${i.id}`} className="group flex items-center justify-between px-5 py-3.5 transition hover:bg-gray-50">
                    <div><div className="font-medium text-gray-900">{i.reference}</div><div className="text-sm text-gray-500">{i.property_address}</div></div>
                    <div className="flex items-center gap-3"><Badge tone={inspectionStatusTone(i.status)}>{inspectionStatusLabel(i.status)}</Badge><ArrowRight className="h-4 w-4 text-gray-300 group-hover:text-brand" /></div>
                  </Link>
                ))}
              </Card>
            )}
          </div>

          {/* Quotes */}
          <div>
            <h2 className="mb-2 flex items-center gap-2 font-semibold"><ReceiptText className="h-4 w-4 text-brand" /> Quotes</h2>
            {quotes.isLoading ? (
              <Skeleton className="h-16 w-full" />
            ) : (quotes.data ?? []).length === 0 ? (
              <Card className="text-sm text-gray-500">Quotes appear here after you send an inspection report.</Card>
            ) : (
              <Card className="divide-y divide-gray-100 p-0">
                {quotes.data!.map((q) => (
                  <Link key={q.id} href={`/app/${orgId}/quotes/${q.id}`} className="group flex items-center justify-between px-5 py-3.5 transition hover:bg-gray-50">
                    <div><div className="font-medium text-gray-900">{q.number}</div><div className="text-sm text-gray-500">{q.currency} {q.total}</div></div>
                    <div className="flex items-center gap-3"><Badge status={q.status}>{quoteStatusLabel(q.status)}</Badge><ArrowRight className="h-4 w-4 text-gray-300 group-hover:text-brand" /></div>
                  </Link>
                ))}
              </Card>
            )}
          </div>

          {/* Properties */}
          <div>
            <h2 className="mb-2 flex items-center gap-2 font-semibold"><Home className="h-4 w-4 text-brand" /> Properties</h2>
            <Card className="divide-y divide-gray-100 p-0">
              {props.map((p) => (
                <div key={p.id} className="px-5 py-3 text-sm"><span className="font-medium text-gray-900">{p.full_address}</span> <span className="capitalize text-gray-500">· {p.property_type.replace("_", " ")}</span></div>
              ))}
              {props.length === 0 && <div className="px-5 py-3 text-sm text-gray-500">No properties.</div>}
            </Card>
          </div>
        </div>

        {/* Start inspection */}
        <Card className="h-fit">
          <h2 className="mb-1 flex items-center gap-2 font-semibold"><Plus className="h-4 w-4 text-brand" /> Start inspection</h2>
          <p className="mb-4 text-sm text-gray-500">Pick a property and template, then fill it on site.</p>
          {(templates.data ?? []).every((t) => !t.versions.some((v) => v.status === "published")) ? (
            <Callout tone="tip" action={<Link href={`/app/${orgId}/templates`}><Button size="sm" variant="secondary">Templates</Button></Link>}>Publish a template first.</Callout>
          ) : (
            <form onSubmit={(e) => { e.preventDefault(); setProperty(propValue); start.mutate(); }} className="space-y-4">
              <Field label="Property">
                <Select value={propValue} onChange={(e) => setProperty(e.target.value)} required>
                  {props.map((p) => <option key={p.id} value={p.id}>{p.full_address}</option>)}
                </Select>
              </Field>
              <Field label="Template" error={templateId && !publishedVersion ? "No published version." : undefined}>
                <Select value={templateId} onChange={(e) => setTemplateId(e.target.value)} required>
                  <option value="">Select…</option>
                  {(templates.data ?? []).map((t) => <option key={t.id} value={t.id}>{t.name}</option>)}
                </Select>
              </Field>
              <Button type="submit" className="w-full" loading={start.isPending} disabled={!publishedVersion || !propValue}>Start inspection</Button>
            </form>
          )}
          <div className="mt-4 space-y-1 border-t border-gray-100 pt-4 text-sm text-gray-500">
            {c?.email && <div className="flex items-center gap-2"><Mail className="h-4 w-4 text-gray-400" /> {c.email}</div>}
            {c?.phone && <div className="flex items-center gap-2"><Phone className="h-4 w-4 text-gray-400" /> {c.phone}</div>}
          </div>
        </Card>
      </div>

      <div className="mt-6">
        <ServicePlansCard orgId={orgId} customerId={customerId} />
      </div>
    </div>
  );
}
