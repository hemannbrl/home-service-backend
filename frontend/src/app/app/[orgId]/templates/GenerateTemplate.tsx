"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import { useMutation } from "@tanstack/react-query";
import { Sparkles } from "lucide-react";
import { endpoints } from "@/lib/endpoints";
import { toApiError } from "@/lib/api";
import { Button, Card, Input } from "@/components/ui";
import type { AIRequest } from "@/lib/types";

/** Describe an inspection type → AI drafts a full template you can edit. */
export function GenerateTemplate({ orgId }: { orgId: string }) {
  const router = useRouter();
  const [prompt, setPrompt] = useState("");
  const [draft, setDraft] = useState<AIRequest | null>(null);
  const [err, setErr] = useState<string | null>(null);

  const generate = useMutation({
    mutationFn: () => endpoints.generateTemplate(orgId, prompt),
    onSuccess: (r) => setDraft(r),
    onError: (e) => setErr(toApiError(e).detail),
  });
  const confirm = useMutation({
    mutationFn: () => endpoints.confirmTemplate(orgId, draft!.id),
    onSuccess: (r) => router.push(`/app/${orgId}/templates/${r.template_version_id}`),
    onError: (e) => setErr(toApiError(e).detail),
  });

  return (
    <Card className="border-brand/30 bg-brand/5">
      <h2 className="mb-1 flex items-center gap-2 font-semibold">
        <Sparkles className="h-4 w-4 text-brand" /> Generate a template with AI
      </h2>
      <p className="mb-3 text-sm text-gray-500">
        Describe the inspection type and get an editable draft in seconds.
      </p>
      <div className="flex gap-2">
        <Input
          placeholder="e.g. Florida 4-point insurance inspection"
          value={prompt}
          onChange={(e) => setPrompt(e.target.value)}
          onKeyDown={(e) => {
            if (e.key === "Enter" && prompt.trim()) generate.mutate();
          }}
        />
        <Button onClick={() => generate.mutate()} disabled={!prompt.trim() || generate.isPending}>
          {generate.isPending ? "Generating…" : "Generate"}
        </Button>
      </div>
      {err && <p className="mt-2 text-sm text-red-600">{err}</p>}
      {draft && (
        <div className="mt-3 rounded-md border border-gray-200 bg-white p-3">
          <div className="text-sm font-medium">{draft.output_json.name}</div>
          <div className="text-xs text-gray-500">
            {(draft.output_json.sections?.length ?? 0)} section
            {(draft.output_json.sections?.length ?? 0) === 1 ? "" : "s"} drafted
          </div>
          <div className="mt-2 flex gap-2">
            <Button onClick={() => confirm.mutate()} disabled={confirm.isPending}>
              {confirm.isPending ? "Creating…" : "Use & edit"}
            </Button>
            <Button variant="secondary" onClick={() => setDraft(null)}>Discard</Button>
          </div>
          <p className="mt-1.5 text-[11px] text-gray-400">Creates an editable draft template — review before publishing.</p>
        </div>
      )}
    </Card>
  );
}
