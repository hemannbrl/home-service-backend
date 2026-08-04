"use client";

import { useMemo, useState } from "react";
import Link from "next/link";
import { useParams, useRouter } from "next/navigation";
import { useMutation, useQuery } from "@tanstack/react-query";
import { ClipboardCheck, Plus, ArrowRight, CheckCircle2, MessageSquare } from "lucide-react";
import { endpoints } from "@/lib/endpoints";
import { inspectionStatusLabel, inspectionStatusTone } from "@/lib/inspection-status";
import { Badge, Button, Card, EmptyState, Field, PageHeader, Select, Skeleton } from "@/components/ui";
import { Callout } from "@/components/callout";
import { ClientChat } from "@/components/client-chat";
import { toApiError } from "@/lib/api";
import type { InspectionSummary } from "@/lib/types";

export default function InspectionsPage() {
  const { orgId } = useParams<{ orgId: string }>();
  const router = useRouter();
  const [property, setProperty] = useState("");
  const [templateId, setTemplateId] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [chat, setChat] = useState<InspectionSummary | null>(null);

  const { data: inspections, isLoading } = useQuery({
    queryKey: ["inspections", orgId],
    queryFn: () => endpoints.listInspections(orgId),
  });
  const { data: properties } = useQuery({ queryKey: ["properties", orgId, ""], queryFn: () => endpoints.listProperties(orgId) });
  const { data: templates } = useQuery({ queryKey: ["templates", orgId], queryFn: () => endpoints.listTemplates(orgId) });

  const publishedVersion = useMemo(() => {
    const t = templates?.find((t) => t.id === templateId);
    return (t?.versions ?? []).filter((v) => v.status === "published").sort((a, b) => b.version_number - a.version_number)[0];
  }, [templates, templateId]);

  const create = useMutation({
    mutationFn: () => endpoints.createInspection(orgId, { property, template_version: publishedVersion!.id }),
    onSuccess: (insp) => router.push(`/app/${orgId}/inspections/${insp.id}`),
    onError: (e) => setError(toApiError(e).detail),
  });

  return (
    <div>
      <PageHeader title="Inspections" subtitle="Create, track, and review inspections." />
      {!publishedVersion && (templates ?? []).every((t) => !t.versions.some((v) => v.status === "published")) && (
        <Callout tone="tip" className="mb-5" action={<Link href={`/app/${orgId}/templates`}><Button size="sm" variant="secondary">Go to templates</Button></Link>}>
          To start an inspection you need a <strong>published template</strong> and a <strong>property</strong>. Build and publish a template first.
        </Callout>
      )}
      <div className="grid gap-6 md:grid-cols-3">
        <div className="md:col-span-2">
          {isLoading ? (
            <div className="space-y-3">{[0, 1, 2, 3].map((i) => <Skeleton key={i} className="h-16 w-full" />)}</div>
          ) : (inspections ?? []).length === 0 ? (
            <EmptyState icon={<ClipboardCheck className="h-6 w-6" />} title="No inspections yet" description="Create one from a published template to get started." />
          ) : (
            <Card className="divide-y divide-gray-100 p-0">
              {inspections!.map((i) => (
                <div key={i.id} className="group flex items-center gap-3 px-5 py-4 transition hover:bg-gray-50">
                  <Link href={`/app/${orgId}/inspections/${i.id}`} className="min-w-0 flex-1">
                    <div className="flex items-center gap-2">
                      <span className="truncate font-medium text-gray-900">{i.customer_name || "Unassigned customer"}</span>
                      {i.receipt_confirmed && (
                        <span className="inline-flex items-center gap-1 rounded-full bg-emerald-50 px-2 py-0.5 text-xs font-medium text-emerald-700">
                          <CheckCircle2 className="h-3 w-3" /> Receipt confirmed
                        </span>
                      )}
                    </div>
                    <div className="truncate text-sm text-gray-500">{i.property_address || "No property"}</div>
                    <div className="mt-0.5 flex flex-wrap items-center gap-x-2 gap-y-0.5 text-xs text-gray-400">
                      <span className="font-mono">{i.reference}</span>
                      {i.scheduled_at && <span>· {new Date(i.scheduled_at).toLocaleDateString(undefined, { month: "short", day: "numeric", year: "numeric" })}</span>}
                      {i.duration_minutes ? <span>· {i.duration_minutes} min</span> : null}
                      {i.assigned_to && <span>· Assigned</span>}
                    </div>
                  </Link>
                  <div className="flex items-center gap-3">
                    {i.status === "published" && (
                      <button
                        onClick={() => setChat(i)}
                        className="relative inline-flex items-center gap-1.5 rounded-lg border border-gray-200 px-2.5 py-1.5 text-sm text-gray-600 transition hover:border-brand hover:text-brand"
                        title="Message client"
                      >
                        <MessageSquare className="h-4 w-4" /> Message
                        {!!i.message_count && (
                          <span className="ml-0.5 rounded-full bg-brand px-1.5 text-xs font-medium text-white">{i.message_count}</span>
                        )}
                      </button>
                    )}
                    <Badge tone={inspectionStatusTone(i.status)}>{inspectionStatusLabel(i.status)}</Badge>
                    <Link href={`/app/${orgId}/inspections/${i.id}`} className="text-gray-300 transition group-hover:text-brand">
                      <ArrowRight className="h-4 w-4" />
                    </Link>
                  </div>
                </div>
              ))}
            </Card>
          )}
        </div>

        <Card className="h-fit">
          <h2 className="mb-4 flex items-center gap-2 font-semibold"><Plus className="h-4 w-4 text-brand" /> New inspection</h2>
          <form onSubmit={(e) => { e.preventDefault(); create.mutate(); }} className="space-y-4">
            <Field label="Property" htmlFor="prop">
              <Select id="prop" value={property} onChange={(e) => setProperty(e.target.value)} required>
                <option value="">Select…</option>
                {(properties ?? []).map((p) => <option key={p.id} value={p.id}>{p.full_address}</option>)}
              </Select>
            </Field>
            <Field label="Template" htmlFor="tmpl" error={templateId && !publishedVersion ? "No published version." : undefined}>
              <Select id="tmpl" value={templateId} onChange={(e) => setTemplateId(e.target.value)} required>
                <option value="">Select…</option>
                {(templates ?? []).map((t) => <option key={t.id} value={t.id}>{t.name}</option>)}
              </Select>
            </Field>
            {error && <p className="text-sm text-red-600">{error}</p>}
            <Button type="submit" className="w-full" loading={create.isPending} disabled={!publishedVersion || !property}>
              Start inspection
            </Button>
          </form>
        </Card>
      </div>

      {chat && (
        <ClientChat
          orgId={orgId}
          inspectionId={chat.id}
          reference={chat.reference}
          open={!!chat}
          onClose={() => setChat(null)}
        />
      )}
    </div>
  );
}
