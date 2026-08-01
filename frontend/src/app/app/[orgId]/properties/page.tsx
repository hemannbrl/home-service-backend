"use client";

import { useState } from "react";
import Link from "next/link";
import { useParams } from "next/navigation";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Home, Plus, Search, Pencil } from "lucide-react";
import { endpoints } from "@/lib/endpoints";
import { Button, Card, EmptyState, Field, Input, Modal, PageHeader, Select, Skeleton } from "@/components/ui";
import { Callout } from "@/components/callout";
import { toApiError } from "@/lib/api";
import { useToast } from "@/components/toast";
import type { Property } from "@/lib/types";

const PROPERTY_TYPES = ["single_family", "multi_family", "condo", "commercial", "industrial", "other"];

export default function PropertiesPage() {
  const { orgId } = useParams<{ orgId: string }>();
  const qc = useQueryClient();
  const toast = useToast();
  const [q, setQ] = useState("");
  const [form, setForm] = useState({ customer: "", address_line1: "", city: "", property_type: "single_family" });

  const { data: properties, isLoading } = useQuery({ queryKey: ["properties", orgId, q], queryFn: () => endpoints.listProperties(orgId, q || undefined) });
  const { data: customers } = useQuery({ queryKey: ["customers", orgId, ""], queryFn: () => endpoints.listCustomers(orgId) });

  const create = useMutation({
    mutationFn: () => endpoints.createProperty(orgId, form),
    onSuccess: () => {
      setForm({ customer: "", address_line1: "", city: "", property_type: "single_family" });
      qc.invalidateQueries({ queryKey: ["properties", orgId] });
      toast.notify("Property added", "success");
    },
    onError: (e) => toast.notify(toApiError(e).detail, "error"),
  });

  const [editing, setEditing] = useState<Property | null>(null);
  const update = useMutation({
    mutationFn: (p: Property) => endpoints.updateProperty(orgId, p.id, {
      address_line1: p.address_line1, address_line2: p.address_line2, city: p.city,
      state: p.state, postal_code: p.postal_code, property_type: p.property_type,
    }),
    onSuccess: () => {
      setEditing(null);
      qc.invalidateQueries({ queryKey: ["properties", orgId] });
      toast.notify("Property updated", "success");
    },
    onError: (e) => toast.notify(toApiError(e).detail, "error"),
  });

  const noCustomers = customers && customers.length === 0;

  return (
    <div>
      <PageHeader title="Properties" subtitle="The physical locations you inspect." />

      {noCustomers ? (
        <Callout tone="tip" className="mb-5" action={<Link href={`/app/${orgId}/customers`}><Button size="sm" variant="secondary">Add customer</Button></Link>}>
          A property belongs to a customer. Add a customer first, then come back to add their property.
        </Callout>
      ) : (
        <Callout className="mb-5">
          Each property is tied to a customer and becomes selectable when you start an inspection.
        </Callout>
      )}

      <div className="grid gap-6 md:grid-cols-3">
        <div className="md:col-span-2">
          <div className="relative mb-4">
            <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-gray-400" />
            <Input placeholder="Search by address, city…" value={q} onChange={(e) => setQ(e.target.value)} className="pl-9" />
          </div>
          {isLoading ? (
            <div className="space-y-2">{[0, 1, 2].map((i) => <Skeleton key={i} className="h-14 w-full" />)}</div>
          ) : (properties ?? []).length === 0 ? (
            <EmptyState icon={<Home className="h-6 w-6" />} title={q ? "No matches" : "No properties yet"} description={q ? "Try a different search." : "Add a property using the form."} />
          ) : (
            <Card className="divide-y divide-gray-100 p-0">
              {properties!.map((p) => (
                <div key={p.id} className="group flex items-center justify-between px-5 py-3.5">
                  <div>
                    <div className="font-medium text-gray-900">{p.full_address}</div>
                    <div className="text-sm capitalize text-gray-500">{p.property_type.replace("_", " ")} · {p.customer_name}</div>
                  </div>
                  <button onClick={() => setEditing(p)} className="rounded-lg p-2 text-gray-400 opacity-0 transition hover:bg-gray-100 hover:text-brand group-hover:opacity-100" title="Edit">
                    <Pencil className="h-4 w-4" />
                  </button>
                </div>
              ))}
            </Card>
          )}
        </div>

        <Card className="h-fit">
          <h2 className="mb-4 flex items-center gap-2 font-semibold"><Plus className="h-4 w-4 text-brand" /> New property</h2>
          <form onSubmit={(e) => { e.preventDefault(); create.mutate(); }} className="space-y-4">
            <Field label="Customer" htmlFor="customer">
              <Select id="customer" value={form.customer} onChange={(e) => setForm({ ...form, customer: e.target.value })} required>
                <option value="">Select…</option>
                {(customers ?? []).map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}
              </Select>
            </Field>
            <Field label="Address" htmlFor="addr"><Input id="addr" value={form.address_line1} onChange={(e) => setForm({ ...form, address_line1: e.target.value })} required placeholder="123 Main St" /></Field>
            <Field label="City" htmlFor="city"><Input id="city" value={form.city} onChange={(e) => setForm({ ...form, city: e.target.value })} placeholder="Springfield" /></Field>
            <Field label="Type" htmlFor="ptype">
              <Select id="ptype" value={form.property_type} onChange={(e) => setForm({ ...form, property_type: e.target.value })} className="capitalize">
                {PROPERTY_TYPES.map((t) => <option key={t} value={t}>{t.replace("_", " ")}</option>)}
              </Select>
            </Field>
            <Button type="submit" className="w-full" loading={create.isPending} disabled={!form.customer}>Add property</Button>
          </form>
        </Card>
      </div>

      <Modal open={!!editing} onClose={() => setEditing(null)} title="Edit property">
        {editing && (
          <form onSubmit={(e) => { e.preventDefault(); update.mutate(editing); }} className="space-y-4">
            <Field label="Address"><Input value={editing.address_line1} onChange={(e) => setEditing({ ...editing, address_line1: e.target.value })} required /></Field>
            <div className="grid grid-cols-2 gap-3">
              <Field label="City"><Input value={editing.city} onChange={(e) => setEditing({ ...editing, city: e.target.value })} /></Field>
              <Field label="State"><Input value={editing.state} onChange={(e) => setEditing({ ...editing, state: e.target.value })} /></Field>
            </div>
            <div className="grid grid-cols-2 gap-3">
              <Field label="Postal code"><Input value={editing.postal_code} onChange={(e) => setEditing({ ...editing, postal_code: e.target.value })} /></Field>
              <Field label="Type">
                <Select value={editing.property_type} onChange={(e) => setEditing({ ...editing, property_type: e.target.value })} className="capitalize">
                  {PROPERTY_TYPES.map((t) => <option key={t} value={t}>{t.replace("_", " ")}</option>)}
                </Select>
              </Field>
            </div>
            <div className="flex justify-end gap-2">
              <Button type="button" variant="secondary" onClick={() => setEditing(null)}>Cancel</Button>
              <Button type="submit" loading={update.isPending}>Save changes</Button>
            </div>
          </form>
        )}
      </Modal>
    </div>
  );
}
