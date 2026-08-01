"use client";

import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { Building2, Check, Compass } from "lucide-react";
import { endpoints } from "@/lib/endpoints";
import { Button, Card, Skeleton, EmptyState } from "@/components/ui";
import { useToast } from "@/components/toast";
import { toApiError } from "@/lib/api";

export default function PortalExplore() {
  const qc = useQueryClient();
  const toast = useToast();
  const { data: orgs, isLoading } = useQuery({ queryKey: ["portal-directory"], queryFn: () => endpoints.portalDirectory() });

  const connect = useMutation({
    mutationFn: (orgId: string) => endpoints.portalConnect(orgId),
    onSuccess: (r) => {
      toast.notify(`Connected with ${r.organization}`, "success");
      qc.invalidateQueries({ queryKey: ["portal-directory"] });
      qc.invalidateQueries({ queryKey: ["portal-summary"] });
    },
    onError: (e) => toast.notify(toApiError(e).detail, "error"),
  });

  return (
    <div>
      <h1 className="mb-1 text-2xl font-semibold tracking-tight">Explore services</h1>
      <p className="mb-6 text-gray-500">Browse inspectors and trades. Connect to request their services.</p>

      {isLoading ? (
        <div className="grid gap-3 sm:grid-cols-2">{[0, 1, 2, 3].map((i) => <Skeleton key={i} className="h-24 w-full" />)}</div>
      ) : (orgs ?? []).length === 0 ? (
        <EmptyState icon={<Compass className="h-6 w-6" />} title="Nothing to explore yet" description="Registered inspectors and trades will show up here." />
      ) : (
        <div className="grid gap-3 sm:grid-cols-2">
          {orgs!.map((o) => (
            <Card key={o.id} className="flex items-center justify-between gap-3">
              <div className="flex items-center gap-3">
                <div className="flex h-11 w-11 items-center justify-center rounded-xl bg-gray-100 text-gray-500"><Building2 className="h-5 w-5" /></div>
                <div>
                  <div className="font-medium">{o.name}</div>
                  <div className="text-xs capitalize text-gray-500">{o.trade_type?.replace("_", " ") || "Service"}</div>
                </div>
              </div>
              {o.connected ? (
                <span className="inline-flex items-center gap-1 rounded-lg bg-emerald-50 px-2.5 py-1.5 text-sm font-medium text-emerald-700"><Check className="h-4 w-4" /> Connected</span>
              ) : (
                <Button size="sm" variant="secondary" onClick={() => connect.mutate(o.id)} loading={connect.isPending && connect.variables === o.id}>Connect</Button>
              )}
            </Card>
          ))}
        </div>
      )}
    </div>
  );
}
