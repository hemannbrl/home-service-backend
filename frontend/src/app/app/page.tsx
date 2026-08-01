"use client";

import { useState } from "react";
import Link from "next/link";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Building2, ArrowRight, Plus } from "lucide-react";
import { endpoints } from "@/lib/endpoints";
import { Button, Card, EmptyState, Field, Input, Select, Skeleton } from "@/components/ui";
import { UserMenu } from "@/components/user-menu";

const TRADES = [
  "roofing", "hvac", "plumbing", "electrical", "pest_control",
  "pool_service", "chimney", "restoration", "foundation", "solar",
  "home_inspection", "other",
];

export default function OrganizationsPage() {
  const qc = useQueryClient();
  const { data: orgs, isLoading } = useQuery({ queryKey: ["organizations"], queryFn: endpoints.listOrganizations });
  const [name, setName] = useState("");
  const [trade, setTrade] = useState("roofing");

  const create = useMutation({
    mutationFn: () => endpoints.createOrganization({ name, trade_type: trade }),
    onSuccess: () => {
      setName("");
      qc.invalidateQueries({ queryKey: ["organizations"] });
    },
  });

  return (
    <div className="min-h-screen bg-gray-50">
      <header className="flex h-16 items-center justify-between border-b border-gray-200 bg-white px-6">
        <div className="flex items-center gap-2.5">
          <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-brand text-sm font-bold text-white">HS</div>
          <span className="font-semibold text-gray-900">Inspection Platform</span>
        </div>
        <UserMenu />
      </header>

      <main className="mx-auto max-w-5xl animate-fade-in px-6 py-10">
        <div className="grid gap-8 md:grid-cols-3">
          <div className="md:col-span-2">
            <h1 className="mb-1 text-2xl font-semibold tracking-tight">Your organizations</h1>
            <p className="mb-6 text-sm text-gray-500">Select a workspace to continue.</p>
            {isLoading ? (
              <div className="space-y-3">
                {[0, 1, 2].map((i) => <Skeleton key={i} className="h-20 w-full" />)}
              </div>
            ) : orgs && orgs.length > 0 ? (
              <div className="grid gap-3 sm:grid-cols-2">
                {orgs.map((o) => (
                  <Link key={o.id} href={`/app/${o.id}`} className="group">
                    <Card className="flex items-center gap-4 transition hover:border-brand/40 hover:shadow-soft">
                      <div className="flex h-11 w-11 items-center justify-center rounded-xl bg-brand/10 text-brand">
                        <Building2 className="h-5 w-5" />
                      </div>
                      <div className="min-w-0 flex-1">
                        <div className="truncate font-medium text-gray-900">{o.name}</div>
                        <div className="truncate text-sm capitalize text-gray-500">{o.trade_type.replace("_", " ")}</div>
                      </div>
                      <ArrowRight className="h-4 w-4 text-gray-300 transition group-hover:translate-x-0.5 group-hover:text-brand" />
                    </Card>
                  </Link>
                ))}
              </div>
            ) : (
              <div className="space-y-3">
                <EmptyState
                  icon={<Building2 className="h-6 w-6" />}
                  title="No organizations yet"
                  description="Create your first workspace to start running inspections."
                />
                <p className="text-center text-sm text-gray-500">
                  Are you a homeowner, not an inspector?{" "}
                  <Link href="/portal" className="font-medium text-brand hover:underline">Go to your portal</Link>
                </p>
              </div>
            )}
          </div>

          <Card className="h-fit">
            <h2 className="mb-4 flex items-center gap-2 font-semibold"><Plus className="h-4 w-4 text-brand" /> New organization</h2>
            <form onSubmit={(e) => { e.preventDefault(); create.mutate(); }} className="space-y-4">
              <Field label="Name" htmlFor="orgname">
                <Input id="orgname" value={name} onChange={(e) => setName(e.target.value)} required placeholder="Acme Roofing" />
              </Field>
              <Field label="Trade" htmlFor="trade">
                <Select id="trade" value={trade} onChange={(e) => setTrade(e.target.value)} className="capitalize">
                  {TRADES.map((t) => <option key={t} value={t}>{t.replace("_", " ")}</option>)}
                </Select>
              </Field>
              <Button type="submit" className="w-full" loading={create.isPending}>Create</Button>
            </form>
          </Card>
        </div>
      </main>
    </div>
  );
}
