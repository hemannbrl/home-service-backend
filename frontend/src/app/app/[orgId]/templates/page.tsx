"use client";

import { useState } from "react";
import Link from "next/link";
import { useParams, useRouter } from "next/navigation";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { FileStack, Plus, ArrowRight, Sparkles, Layers } from "lucide-react";
import { endpoints } from "@/lib/endpoints";
import { Badge, Button, Card, EmptyState, Field, Input, PageHeader, Skeleton } from "@/components/ui";
import { Callout } from "@/components/callout";
import { toApiError } from "@/lib/api";
import { useToast } from "@/components/toast";
import { GenerateTemplate } from "./GenerateTemplate";

export default function TemplatesPage() {
  const { orgId } = useParams<{ orgId: string }>();
  const router = useRouter();
  const qc = useQueryClient();
  const toast = useToast();
  const [name, setName] = useState("");
  const [industry, setIndustry] = useState("");

  const { data: templates, isLoading } = useQuery({
    queryKey: ["templates", orgId],
    queryFn: () => endpoints.listTemplates(orgId),
  });

  const create = useMutation({
    mutationFn: () => endpoints.createTemplate(orgId, { name, industry, schema: { sections: [] } }),
    onSuccess: (version) => {
      setName("");
      setIndustry("");
      qc.invalidateQueries({ queryKey: ["templates", orgId] });
      toast.notify("Template created — build your checklist", "success");
      router.push(`/app/${orgId}/templates/${version.template}`);
    },
    onError: (e) => toast.notify(toApiError(e).detail, "error"),
  });

  const { data: starters } = useQuery({ queryKey: ["starters", orgId], queryFn: () => endpoints.listStarterTemplates(orgId) });

  const useStarter = useMutation({
    mutationFn: (key: string) => endpoints.useStarterTemplate(orgId, key),
    onSuccess: (version) => {
      qc.invalidateQueries({ queryKey: ["templates", orgId] });
      toast.notify("Example added as an editable draft", "success");
      router.push(`/app/${orgId}/templates/${version.template}`);
    },
    onError: (e) => toast.notify(toApiError(e).detail, "error"),
  });

  const publishedCount = (v: { status: string }[]) => v.filter((x) => x.status === "published").length;

  return (
    <div>
      <PageHeader title="Inspection templates" subtitle="Reusable checklists your technicians fill out in the field." />

      <div className="mb-6">
        <GenerateTemplate orgId={orgId} />
      </div>

      {/* Start from an example */}
      {starters && starters.length > 0 && (
        <div className="mb-8">
          <div className="mb-3 flex items-center gap-2">
            <Sparkles className="h-4 w-4 text-brand" />
            <h2 className="font-semibold">Start from an example</h2>
            <span className="text-sm text-gray-400">— pick one, it becomes an editable draft</span>
          </div>
          <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
            {starters.slice(0, 6).map((s) => (
              <Card key={s.key} className="flex flex-col">
                <div className="mb-1 flex items-center gap-2">
                  <div className="rounded-lg bg-brand/10 p-1.5 text-brand"><Layers className="h-4 w-4" /></div>
                  <span className="font-medium">{s.name}</span>
                </div>
                <p className="mb-3 flex-1 text-sm text-gray-500">{s.description}</p>
                <div className="mb-3 flex items-center gap-2">
                  <Badge tone="blue">{s.industry.replace("_", " ")}</Badge>
                  <span className="text-xs text-gray-400">{s.section_count} sections · {s.field_count} fields</span>
                </div>
                <Button variant="secondary" size="sm" onClick={() => useStarter.mutate(s.key)} loading={useStarter.isPending && useStarter.variables === s.key}>
                  Use this template
                </Button>
              </Card>
            ))}
          </div>
        </div>
      )}

      <Callout className="mb-5" tone="tip">Or build your own from scratch below.</Callout>

      <div className="grid gap-6 md:grid-cols-3">
        <div className="md:col-span-2">
          {isLoading ? (
            <div className="space-y-3">{[0, 1].map((i) => <Skeleton key={i} className="h-16 w-full" />)}</div>
          ) : (templates ?? []).length === 0 ? (
            <EmptyState
              icon={<FileStack className="h-6 w-6" />}
              title="No templates yet"
              description="Create a template, add sections and fields, then publish it to use in inspections."
            />
          ) : (
            <Card className="divide-y divide-gray-100 p-0">
              {[...templates!].sort((a, b) => b.created_at.localeCompare(a.created_at)).map((t) => (
                <Link key={t.id} href={`/app/${orgId}/templates/${t.id}`} className="group flex items-center justify-between px-5 py-4 transition hover:bg-gray-50">
                  <div>
                    <div className="font-medium text-gray-900">{t.name}</div>
                    <div className="text-sm text-gray-500">
                      {t.versions.length} version(s)
                      {publishedCount(t.versions) === 0 && " · not published yet"}
                    </div>
                  </div>
                  <div className="flex items-center gap-3">
                    <Badge status={t.status}>{t.status}</Badge>
                    <ArrowRight className="h-4 w-4 text-gray-300 transition group-hover:translate-x-0.5 group-hover:text-brand" />
                  </div>
                </Link>
              ))}
            </Card>
          )}
        </div>

        <Card className="h-fit">
          <h2 className="mb-4 flex items-center gap-2 font-semibold"><Plus className="h-4 w-4 text-brand" /> New template</h2>
          <form onSubmit={(e) => { e.preventDefault(); create.mutate(); }} className="space-y-4">
            <Field label="Name" htmlFor="tname"><Input id="tname" value={name} onChange={(e) => setName(e.target.value)} required placeholder="Roof Inspection" /></Field>
            <Field label="Industry (optional)" htmlFor="tind"><Input id="tind" value={industry} onChange={(e) => setIndustry(e.target.value)} placeholder="roofing" /></Field>
            <Button type="submit" className="w-full" loading={create.isPending}>Create & build</Button>
          </form>
        </Card>
      </div>
    </div>
  );
}
