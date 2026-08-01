"use client";

import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { KeyRound, Webhook as WebhookIcon, Copy, Trash2 } from "lucide-react";
import { endpoints } from "@/lib/endpoints";
import { toApiError } from "@/lib/api";
import { Button, Card, Field, Input } from "@/components/ui";
import { useToast } from "@/components/toast";

const EVENTS = ["report.published", "quote.sent", "quote.approved", "inspection.scheduled", "intake.requested"];

export function DevelopersCard({ orgId }: { orgId: string }) {
  const qc = useQueryClient();
  const toast = useToast();
  const [tokenName, setTokenName] = useState("");
  const [newToken, setNewToken] = useState<string | null>(null);
  const [hookUrl, setHookUrl] = useState("");
  const [newSecret, setNewSecret] = useState<string | null>(null);

  const tokens = useQuery({ queryKey: ["api-tokens", orgId], queryFn: () => endpoints.listApiTokens(orgId) });
  const hooks = useQuery({ queryKey: ["webhooks", orgId], queryFn: () => endpoints.listWebhooks(orgId) });

  const createToken = useMutation({
    mutationFn: () => endpoints.createApiToken(orgId, tokenName || "API token"),
    onSuccess: (r) => { setNewToken(r.token); setTokenName(""); qc.invalidateQueries({ queryKey: ["api-tokens", orgId] }); },
    onError: (e) => toast.notify(toApiError(e).detail, "error"),
  });
  const revokeToken = useMutation({
    mutationFn: (id: string) => endpoints.revokeApiToken(orgId, id),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["api-tokens", orgId] }),
  });
  const createHook = useMutation({
    mutationFn: () => endpoints.createWebhook(orgId, { url: hookUrl, event_types: EVENTS }),
    onSuccess: (r) => { setNewSecret(r.secret); setHookUrl(""); qc.invalidateQueries({ queryKey: ["webhooks", orgId] }); },
    onError: (e) => toast.notify(toApiError(e).detail, "error"),
  });
  const delHook = useMutation({
    mutationFn: (id: string) => endpoints.deleteWebhook(orgId, id),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["webhooks", orgId] }),
  });

  const copy = (t: string) => { navigator.clipboard?.writeText(t); toast.notify("Copied", "success"); };

  return (
    <Card>
      <h2 className="mb-1 flex items-center gap-2 font-semibold"><KeyRound className="h-4 w-4 text-brand" /> Developer API</h2>
      <p className="mb-4 text-sm text-gray-500">Bearer tokens for the read API (<code>/api/v1/ext/…</code>) and outbound webhooks.</p>

      {newToken && (
        <div className="mb-3 rounded-lg bg-amber-50 p-3 text-sm">
          <div className="mb-1 font-medium text-amber-800">Copy your token now — it won&apos;t be shown again:</div>
          <div className="flex items-center gap-2">
            <code className="min-w-0 flex-1 truncate rounded bg-white px-2 py-1 text-xs">{newToken}</code>
            <button onClick={() => copy(newToken)} className="rounded p-1.5 text-gray-500 hover:bg-white"><Copy className="h-4 w-4" /></button>
          </div>
        </div>
      )}
      <form onSubmit={(e) => { e.preventDefault(); createToken.mutate(); }} className="mb-3 flex items-end gap-2">
        <Field label="New token name" className="flex-1"><Input value={tokenName} onChange={(e) => setTokenName(e.target.value)} placeholder="e.g. Zapier" /></Field>
        <Button type="submit" loading={createToken.isPending}>Create token</Button>
      </form>
      <div className="mb-6 divide-y divide-gray-100 rounded-lg border border-gray-100">
        {(tokens.data ?? []).length === 0 ? <p className="p-3 text-sm text-gray-400">No tokens yet.</p> : (tokens.data ?? []).map((t) => (
          <div key={t.id} className="flex items-center justify-between px-3 py-2 text-sm">
            <span className={t.revoked ? "text-gray-400 line-through" : "text-gray-800"}>{t.name} · <code className="text-xs">{t.prefix}…</code></span>
            {!t.revoked && <button onClick={() => revokeToken.mutate(t.id)} className="text-xs text-red-600 hover:underline">Revoke</button>}
          </div>
        ))}
      </div>

      <h3 className="mb-2 flex items-center gap-2 text-sm font-semibold text-gray-700"><WebhookIcon className="h-4 w-4 text-brand" /> Webhooks</h3>
      {newSecret && (
        <div className="mb-3 rounded-lg bg-amber-50 p-3 text-sm">
          <div className="mb-1 font-medium text-amber-800">Signing secret (X-HS-Signature = HMAC-SHA256):</div>
          <code className="block truncate rounded bg-white px-2 py-1 text-xs">{newSecret}</code>
        </div>
      )}
      <form onSubmit={(e) => { e.preventDefault(); if (hookUrl) createHook.mutate(); }} className="mb-3 flex items-end gap-2">
        <Field label="Webhook URL" className="flex-1"><Input type="url" value={hookUrl} onChange={(e) => setHookUrl(e.target.value)} placeholder="https://…" /></Field>
        <Button type="submit" variant="secondary" loading={createHook.isPending} disabled={!hookUrl}>Add</Button>
      </form>
      <div className="divide-y divide-gray-100 rounded-lg border border-gray-100">
        {(hooks.data ?? []).length === 0 ? <p className="p-3 text-sm text-gray-400">No webhooks yet.</p> : (hooks.data ?? []).map((w) => (
          <div key={w.id} className="flex items-center justify-between px-3 py-2 text-sm">
            <span className="min-w-0 truncate text-gray-800">{w.url}</span>
            <button onClick={() => delHook.mutate(w.id)} className="rounded p-1.5 text-gray-400 hover:text-red-600"><Trash2 className="h-4 w-4" /></button>
          </div>
        ))}
      </div>
    </Card>
  );
}
