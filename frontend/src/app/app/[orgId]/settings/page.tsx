"use client";

import { useState } from "react";
import { useParams, useRouter } from "next/navigation";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { AlertTriangle } from "lucide-react";
import { endpoints } from "@/lib/endpoints";
import { toApiError } from "@/lib/api";
import { Badge, Button, Card, Field, Input, Modal } from "@/components/ui";
import { useToast } from "@/components/toast";
import { DevelopersCard } from "@/components/developers-card";
import { AISettings } from "./AISettings";

type Sub = {
  subscription: { plan_name: string; status: string } | null;
  limits: { max_users: number; max_inspections_per_month: number; features: string[] };
};

export default function SettingsPage() {
  const { orgId } = useParams<{ orgId: string }>();
  const router = useRouter();
  const toast = useToast();
  const qc = useQueryClient();
  const [invite, setInvite] = useState({ email: "", role_slug: "inspector" });
  const [msg, setMsg] = useState<string | null>(null);
  const [confirmDelete, setConfirmDelete] = useState(false);
  const [confirmText, setConfirmText] = useState("");

  const { data: orgs } = useQuery({ queryKey: ["organizations"], queryFn: endpoints.listOrganizations });
  const org = orgs?.find((o) => o.id === orgId);
  const { data: members } = useQuery({ queryKey: ["members", orgId], queryFn: () => endpoints.listMembers(orgId) });
  const { data: roles } = useQuery({ queryKey: ["roles", orgId], queryFn: () => endpoints.listRoles(orgId) });
  const { data: plans } = useQuery({ queryKey: ["plans", orgId], queryFn: () => endpoints.listPlans(orgId) });
  const { data: sub } = useQuery<Sub>({ queryKey: ["subscription", orgId], queryFn: () => endpoints.getSubscription(orgId) as Promise<Sub> });

  const del = useMutation({
    mutationFn: () => endpoints.deleteOrganization(orgId),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["organizations"] });
      toast.notify("Organization deleted", "success");
      router.replace("/app");
    },
    onError: (e) => toast.notify(toApiError(e).detail, "error"),
  });

  const doInvite = useMutation({
    mutationFn: () => endpoints.inviteMember(orgId, invite),
    onSuccess: () => {
      setInvite({ email: "", role_slug: "inspector" });
      setMsg("Invitation sent.");
      qc.invalidateQueries({ queryKey: ["members", orgId] });
    },
    onError: (e) => setMsg(toApiError(e).detail),
  });

  return (
    <div className="space-y-6">
      <h1 className="text-2xl font-semibold">Settings</h1>
      {msg && <p className="text-sm text-gray-600">{msg}</p>}

      {/* Subscription */}
      <Card>
        <h2 className="mb-3 font-semibold">Subscription</h2>
        {sub && (
          <div className="text-sm text-gray-600">
            <div>
              Plan: <span className="font-medium">{sub.subscription?.plan_name ?? "Trial"}</span>
              {sub.subscription && <Badge tone="low">{sub.subscription.status}</Badge>}
            </div>
            <div className="mt-1">
              Limits: {sub.limits.max_users} members · {sub.limits.max_inspections_per_month} inspections/month
            </div>
            <div className="mt-1">Features: {sub.limits.features.join(", ")}</div>
          </div>
        )}
      </Card>

      {/* Plans */}
      <Card>
        <h2 className="mb-3 font-semibold">Plans</h2>
        <div className="grid gap-3 md:grid-cols-3">
          {(plans ?? []).map((p) => (
            <div key={p.code} className="rounded-md border border-gray-200 p-4">
              <div className="font-medium">{p.name}</div>
              <div className="text-2xl font-semibold">${p.price}<span className="text-sm text-gray-400">/{p.interval}</span></div>
              <ul className="mt-2 space-y-1 text-xs text-gray-500">
                <li>{p.max_users} members</li>
                <li>{p.max_inspections_per_month} inspections/mo</li>
                {p.features.map((f) => <li key={f}>{f.replace(/_/g, " ")}</li>)}
              </ul>
            </div>
          ))}
        </div>
      </Card>

      {/* Members */}
      <Card>
        <h2 className="mb-3 font-semibold">Members</h2>
        <div className="mb-4 space-y-2">
          {(members ?? []).map((m) => (
            <div key={m.id} className="flex items-center justify-between rounded-md border border-gray-100 p-2 text-sm">
              <span>{m.user_email}</span>
              <span className="flex items-center gap-2">
                <span className="text-gray-500">{m.role_name}</span>
                <Badge tone={m.status === "active" ? "low" : "info"}>{m.status}</Badge>
              </span>
            </div>
          ))}
        </div>
        <form onSubmit={(e) => { e.preventDefault(); doInvite.mutate(); }} className="grid gap-2 md:grid-cols-3">
          <Input type="email" placeholder="Email" value={invite.email} onChange={(e) => setInvite({ ...invite, email: e.target.value })} required />
          <select
            value={invite.role_slug}
            onChange={(e) => setInvite({ ...invite, role_slug: e.target.value })}
            className="rounded-md border border-gray-300 px-3 py-2 text-sm"
          >
            {(roles ?? []).map((r) => (
              <option key={r.slug} value={r.slug}>{r.name}</option>
            ))}
          </select>
          <Button type="submit" disabled={doInvite.isPending}>Invite member</Button>
        </form>
      </Card>

      <DevelopersCard orgId={orgId} />

      <AISettings orgId={orgId} />

      {/* Danger zone */}
      <Card className="border-red-200">
        <h2 className="mb-1 flex items-center gap-2 font-semibold text-red-700"><AlertTriangle className="h-4 w-4" /> Danger zone</h2>
        <p className="mb-4 text-sm text-gray-500">
          Deleting this organization permanently removes all of its customers, properties,
          inspections, reports, and quotes. This cannot be undone.
        </p>
        <Button variant="danger" onClick={() => { setConfirmDelete(true); setConfirmText(""); }}>
          Delete organization
        </Button>
      </Card>

      <Modal open={confirmDelete} onClose={() => setConfirmDelete(false)} title="Delete organization">
        <p className="mb-4 text-sm text-gray-600">
          This will permanently delete <strong>{org?.name}</strong> and all its data. To confirm,
          type the organization name below.
        </p>
        <Field label={`Type “${org?.name}” to confirm`}>
          <Input value={confirmText} onChange={(e) => setConfirmText(e.target.value)} placeholder={org?.name} />
        </Field>
        <div className="mt-4 flex justify-end gap-2">
          <Button variant="secondary" onClick={() => setConfirmDelete(false)}>Cancel</Button>
          <Button variant="danger" loading={del.isPending} disabled={confirmText !== org?.name} onClick={() => del.mutate()}>
            Delete permanently
          </Button>
        </div>
      </Modal>
    </div>
  );
}
