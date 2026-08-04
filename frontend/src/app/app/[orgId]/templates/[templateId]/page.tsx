"use client";

import { useEffect, useMemo, useState } from "react";
import { useParams } from "next/navigation";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Plus, Trash2, Layers, Rocket, Save, ListChecks } from "lucide-react";
import { endpoints } from "@/lib/endpoints";
import { toApiError } from "@/lib/api";
import { Badge, Button, Card, EmptyState, Field, Input, PageHeader, Select } from "@/components/ui";
import { useToast } from "@/components/toast";
import type { TemplateSchema, TemplateSection } from "@/lib/types";

const FIELD_TYPES: { value: string; label: string }[] = [
  { value: "text", label: "Short text" },
  { value: "long_text", label: "Long text / notes" },
  { value: "boolean", label: "Yes / No" },
  { value: "pass_fail", label: "Pass / Fail" },
  { value: "select", label: "Single choice" },
  { value: "multi_select", label: "Multiple choice" },
  { value: "number", label: "Number" },
  { value: "measurement", label: "Measurement" },
  { value: "date", label: "Date" },
  { value: "signature", label: "Signature" },
  { value: "photo", label: "Photo" },
];

let keySeq = 0;
const newKey = (prefix: string) => `${prefix}_${Date.now().toString(36)}_${keySeq++}`;

export default function TemplateDetailPage() {
  const { orgId, templateId } = useParams<{ orgId: string; templateId: string }>();
  const qc = useQueryClient();
  const toast = useToast();
  const [schema, setSchema] = useState<TemplateSchema>({ sections: [] });
  const [activeVersionId, setActiveVersionId] = useState<string | null>(null);

  const { data: template } = useQuery({
    queryKey: ["template", orgId, templateId],
    queryFn: () => endpoints.getTemplate(orgId, templateId),
  });
  const draft = template?.versions.find((v) => v.status === "draft");
  const { data: version } = useQuery({
    queryKey: ["version", orgId, draft?.id],
    queryFn: () => endpoints.getVersion(orgId, draft!.id),
    enabled: !!draft,
  });

  useEffect(() => {
    if (version) {
      // eslint-disable-next-line react-hooks/set-state-in-effect -- intentional guarded one-shot / server-state sync
      setSchema(version.schema ?? { sections: [] });
      setActiveVersionId(version.id);
    }
  }, [version]);

  const totalFields = useMemo(
    () => schema.sections.reduce((n, s) => n + s.fields.length, 0),
    [schema],
  );
  const canPublish = schema.sections.length > 0 && totalFields > 0;

  const save = useMutation({
    mutationFn: () => endpoints.updateVersionSchema(orgId, activeVersionId!, schema),
    onSuccess: () => toast.notify("Draft saved", "success"),
    onError: (e) => toast.notify(toApiError(e).detail, "error"),
  });

  const publish = useMutation({
    mutationFn: async () => {
      await endpoints.updateVersionSchema(orgId, activeVersionId!, schema); // save first
      return endpoints.publishVersion(orgId, activeVersionId!);
    },
    onSuccess: () => {
      toast.notify("Published — this version is now live", "success");
      qc.invalidateQueries({ queryKey: ["template", orgId, templateId] });
    },
    onError: (e) => toast.notify(toApiError(e).detail, "error"),
  });

  const newVersion = useMutation({
    mutationFn: () => endpoints.createTemplateVersion(orgId, templateId),
    onSuccess: () => {
      toast.notify("New draft version created", "success");
      qc.invalidateQueries({ queryKey: ["template", orgId, templateId] });
    },
    onError: (e) => toast.notify(toApiError(e).detail, "error"),
  });

  // --- schema mutators ---
  const setSections = (sections: TemplateSection[]) => setSchema({ sections });
  const addSection = () =>
    setSections([...schema.sections, { key: newKey("section"), title: "New section", fields: [] }]);
  const removeSection = (i: number) => setSections(schema.sections.filter((_, idx) => idx !== i));
  const updateSection = (i: number, patch: Partial<TemplateSection>) =>
    setSections(schema.sections.map((s, idx) => (idx === i ? { ...s, ...patch } : s)));
  const addField = (si: number) =>
    updateSection(si, {
      fields: [...schema.sections[si].fields, { key: newKey("field"), type: "text", label: "New field", required: false }],
    });
  const removeField = (si: number, fi: number) =>
    updateSection(si, { fields: schema.sections[si].fields.filter((_, idx) => idx !== fi) });
  const updateField = (si: number, fi: number, patch: Record<string, unknown>) =>
    updateSection(si, {
      fields: schema.sections[si].fields.map((f, idx) => (idx === fi ? { ...f, ...patch } : f)),
    });

  if (!template) return <p className="text-gray-400">Loading…</p>;

  const published = template.versions.filter((v) => v.status === "published");

  return (
    <div>
      <PageHeader
        title={template.name}
        subtitle={`${template.industry || "general"} · ${template.status}`}
        actions={
          <div className="flex flex-wrap items-center gap-2">
            <Button variant="secondary" onClick={() => save.mutate()} loading={save.isPending} disabled={!draft}>
              <Save className="h-4 w-4" /> Save draft
            </Button>
            <Button onClick={() => publish.mutate()} loading={publish.isPending} disabled={!draft || !canPublish}>
              <Rocket className="h-4 w-4" /> Publish
            </Button>
          </div>
        }
      />

      <div className="mb-5 flex flex-wrap items-center gap-2">
        {template.versions.map((v) => (
          <Badge key={v.id} status={v.status}>v{v.version_number} · {v.status}</Badge>
        ))}
      </div>

      {!draft ? (
        <EmptyState
          icon={<ListChecks className="h-6 w-6" />}
          title="This template is published and locked"
          description={`Version ${published[0]?.version_number ?? ""} is live and ready to use in inspections. Published versions are immutable — start a new version to make changes.`}
          action={<Button onClick={() => newVersion.mutate()} loading={newVersion.isPending}><Plus className="h-4 w-4" /> New version</Button>}
        />
      ) : (
        <>
          {/* Guidance banner */}
          <Card className="mb-5 border-brand/20 bg-brand/5">
            <p className="text-sm text-brand-700">
              <strong>Build your checklist:</strong> add sections (e.g. “Exterior”, “Safety”),
              then add fields to each. When you have at least one field, publish to make it usable
              in inspections.
            </p>
          </Card>

          {schema.sections.length === 0 ? (
            <EmptyState
              icon={<Layers className="h-6 w-6" />}
              title="Start building your checklist"
              description="Add your first section to begin."
              action={<Button onClick={addSection}><Plus className="h-4 w-4" /> Add section</Button>}
            />
          ) : (
            <div className="space-y-4">
              {schema.sections.map((section, si) => (
                <Card key={section.key} className="animate-fade-in">
                  <div className="mb-4 flex items-center gap-2">
                    <Layers className="h-4 w-4 text-brand" />
                    <Input
                      value={section.title}
                      onChange={(e) => updateSection(si, { title: e.target.value })}
                      className="flex-1 font-medium"
                      placeholder="Section title"
                    />
                    <button
                      onClick={() => removeSection(si)}
                      className="rounded-lg p-2 text-gray-400 transition hover:bg-red-50 hover:text-red-600"
                      title="Remove section"
                    >
                      <Trash2 className="h-4 w-4" />
                    </button>
                  </div>

                  <div className="space-y-2">
                    {section.fields.length === 0 && (
                      <p className="rounded-lg bg-gray-50 px-3 py-2 text-xs text-gray-400">
                        No fields yet — add one below.
                      </p>
                    )}
                    {section.fields.map((field, fi) => {
                      const isChoice = field.type === "select" || field.type === "multi_select";
                      const isMeasure = field.type === "measurement";
                      return (
                        <div key={field.key} className="rounded-xl border border-gray-100 bg-gray-50/60 p-3">
                          <div className="grid gap-2 sm:grid-cols-12">
                            <Field label="Question / label" className="sm:col-span-5">
                              <Input value={field.label} onChange={(e) => updateField(si, fi, { label: e.target.value })} placeholder="e.g. Missing shingles?" />
                            </Field>
                            <Field label="Answer type" className="sm:col-span-3">
                              <Select value={field.type} onChange={(e) => updateField(si, fi, { type: e.target.value })}>
                                {FIELD_TYPES.map((t) => <option key={t.value} value={t.value}>{t.label}</option>)}
                              </Select>
                            </Field>
                            <Field label={isChoice ? "Options (comma-sep)" : isMeasure ? "Unit" : " "} className="sm:col-span-3">
                              {isChoice ? (
                                <Input
                                  value={(field.options ?? []).join(", ")}
                                  onChange={(e) => updateField(si, fi, { options: e.target.value.split(",").map((o) => o.trim()).filter(Boolean) })}
                                  placeholder="Minor, Moderate, Severe"
                                />
                              ) : isMeasure ? (
                                <Input value={field.unit ?? ""} onChange={(e) => updateField(si, fi, { unit: e.target.value })} placeholder="in, ft, psi…" />
                              ) : (
                                <div className="h-10" />
                              )}
                            </Field>
                            <div className="flex items-end justify-between sm:col-span-1">
                              <button
                                onClick={() => removeField(si, fi)}
                                className="mb-1 rounded-lg p-2 text-gray-400 transition hover:bg-red-50 hover:text-red-600"
                                title="Remove field"
                              >
                                <Trash2 className="h-4 w-4" />
                              </button>
                            </div>
                          </div>
                          <label className="mt-1 flex items-center gap-2 text-sm text-gray-600">
                            <input type="checkbox" checked={!!field.required} onChange={(e) => updateField(si, fi, { required: e.target.checked })} className="rounded border-gray-300" />
                            Required
                          </label>
                        </div>
                      );
                    })}
                    <Button variant="secondary" size="sm" onClick={() => addField(si)}><Plus className="h-3.5 w-3.5" /> Add field</Button>
                  </div>
                </Card>
              ))}

              <Button variant="secondary" onClick={addSection}><Plus className="h-4 w-4" /> Add section</Button>

              {!canPublish && (
                <p className="text-xs text-gray-400">Add at least one field to a section before publishing.</p>
              )}
            </div>
          )}
        </>
      )}
    </div>
  );
}
