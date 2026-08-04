"use client";

import { useState } from "react";
import { useParams } from "next/navigation";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import Link from "next/link";
import { Users, Plus, Search, Pencil, Send, ArrowRight } from "lucide-react";
import { endpoints } from "@/lib/endpoints";
import { Button, Card, EmptyState, Field, Input, Modal, PageHeader, Skeleton } from "@/components/ui";
import { Callout } from "@/components/callout";
import { toApiError } from "@/lib/api";
import { useToast } from "@/components/toast";
import type { Customer } from "@/lib/types";

export default function CustomersPage() {
  const { orgId } = useParams<{ orgId: string }>();
  const qc = useQueryClient();
  const toast = useToast();
  const [q, setQ] = useState("");
  const [form, setForm] = useState({ name: "", address: "", email: "", phone: "" });
  const [intakeText, setIntakeText] = useState("");
  const parseIntake = useMutation({
    mutationFn: () => endpoints.parseIntake(orgId, intakeText),
    onSuccess: (r) =>
      setForm((f) => ({
        name: r.output_json.name || f.name,
        address: r.output_json.address || f.address,
        email: r.output_json.email || f.email,
        phone: r.output_json.phone || f.phone,
      })),
  });

  const { data: customers, isLoading } = useQuery({
    queryKey: ["customers", orgId, q],
    queryFn: () => endpoints.listCustomers(orgId, q || undefined),
  });

  const create = useMutation({
    // Create the customer, then their first property from the required address.
    mutationFn: async () => {
      const customer = await endpoints.createCustomer(orgId, {
        name: form.name,
        email: form.email,
        phone: form.phone,
      });
      await endpoints.createProperty(orgId, {
        customer: customer.id,
        address_line1: form.address,
        property_type: "single_family",
      });
      return customer;
    },
    onSuccess: () => {
      setForm({ name: "", address: "", email: "", phone: "" });
      qc.invalidateQueries({ queryKey: ["customers", orgId] });
      qc.invalidateQueries({ queryKey: ["properties", orgId] });
      toast.notify("Customer & property added", "success");
    },
    onError: (e) => toast.notify(toApiError(e).detail, "error"),
  });

  const [editing, setEditing] = useState<Customer | null>(null);
  const update = useMutation({
    mutationFn: (c: Customer) => endpoints.updateCustomer(orgId, c.id, { name: c.name, email: c.email, phone: c.phone, notes: c.notes }),
    onSuccess: () => {
      setEditing(null);
      qc.invalidateQueries({ queryKey: ["customers", orgId] });
      toast.notify("Customer updated", "success");
    },
    onError: (e) => toast.notify(toApiError(e).detail, "error"),
  });

  // Request info: homeowner self-fills their details via an emailed link.
  const [intakeOpen, setIntakeOpen] = useState(false);
  const [intake, setIntake] = useState({ email: "", message: "" });
  const requestInfo = useMutation({
    mutationFn: () => endpoints.requestIntake(orgId, intake),
    onSuccess: () => {
      setIntakeOpen(false);
      setIntake({ email: "", message: "" });
      toast.notify("Request sent to homeowner", "success");
    },
    onError: (e) => toast.notify(toApiError(e).detail, "error"),
  });

  return (
    <div>
      <PageHeader
        title="Customers"
        subtitle="The people who receive your inspection reports."
        actions={<Button variant="secondary" onClick={() => setIntakeOpen(true)}><Send className="h-4 w-4" /> Request info</Button>}
      />
      <Callout className="mb-5">
        <strong>Request info</strong> emails a homeowner a link to fill in their own details — it
        creates their profile and property automatically. Or add one manually below.
      </Callout>

      <div className="grid gap-6 md:grid-cols-3">
        <div className="md:col-span-2">
          <div className="relative mb-4">
            <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-gray-400" />
            <Input placeholder="Search by name, email, phone…" value={q} onChange={(e) => setQ(e.target.value)} className="pl-9" />
          </div>
          {isLoading ? (
            <div className="space-y-2">{[0, 1, 2].map((i) => <Skeleton key={i} className="h-14 w-full" />)}</div>
          ) : (customers ?? []).length === 0 ? (
            <EmptyState icon={<Users className="h-6 w-6" />} title={q ? "No matches" : "No customers yet"} description={q ? "Try a different search." : "Add your first customer using the form."} />
          ) : (
            <Card className="divide-y divide-gray-100 p-0">
              {[...customers!].sort((a, b) => b.created_at.localeCompare(a.created_at)).map((c) => (
                <div key={c.id} className="group flex items-center gap-2 px-5 py-3.5">
                  <Link href={`/app/${orgId}/customers/${c.id}`} className="min-w-0 flex-1">
                    <div className="truncate font-medium text-gray-900 group-hover:text-brand">{c.name}</div>
                    <div className="truncate text-sm text-gray-500">{[c.email, c.phone].filter(Boolean).join(" · ") || "No contact details"}</div>
                    <div className="mt-0.5 flex flex-wrap items-center gap-x-2 text-xs text-gray-400">
                      {c.preferred_contact_method && <span className="capitalize">Prefers {c.preferred_contact_method}</span>}
                      {c.notes && <span className="truncate">· {c.notes}</span>}
                    </div>
                  </Link>
                  <button onClick={() => setEditing(c)} className="rounded-lg p-2 text-gray-400 opacity-0 transition hover:bg-gray-100 hover:text-brand group-hover:opacity-100" title="Edit">
                    <Pencil className="h-4 w-4" />
                  </button>
                  <Link href={`/app/${orgId}/customers/${c.id}`} className="rounded-lg p-2 text-gray-300 transition group-hover:text-brand" title="Open">
                    <ArrowRight className="h-4 w-4" />
                  </Link>
                </div>
              ))}
            </Card>
          )}
        </div>

        <Card className="h-fit">
          <h2 className="mb-4 flex items-center gap-2 font-semibold"><Plus className="h-4 w-4 text-brand" /> New customer</h2>

          <div className="mb-4 rounded-lg border border-dashed border-brand/40 bg-brand/5 p-3">
            <label className="mb-1 block text-sm font-medium text-gray-700">Paste a request — AI fills the form</label>
            <textarea
              className="w-full rounded-md border border-gray-300 px-3 py-2 text-sm"
              rows={2}
              placeholder="e.g. Hi, this is Jane Nguyen at 12 Oak St, reach me at 555-0142 or jane@x.com"
              value={intakeText}
              onChange={(e) => setIntakeText(e.target.value)}
            />
            <Button
              variant="secondary"
              className="mt-1 w-full"
              onClick={() => parseIntake.mutate()}
              disabled={!intakeText.trim() || parseIntake.isPending}
            >
              {parseIntake.isPending ? "Parsing…" : "✨ Parse & fill"}
            </Button>
          </div>

          <form onSubmit={(e) => { e.preventDefault(); create.mutate(); }} className="space-y-4">
            <Field label="Name" htmlFor="name"><Input id="name" value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} required placeholder="Jane Homeowner" /></Field>
            <Field label="Property address" htmlFor="address"><Input id="address" value={form.address} onChange={(e) => setForm({ ...form, address: e.target.value })} required placeholder="123 Main St" /></Field>
            <Field label="Email (optional)" htmlFor="email"><Input id="email" type="email" value={form.email} onChange={(e) => setForm({ ...form, email: e.target.value })} placeholder="jane@example.com" /></Field>
            <Field label="Phone (optional)" htmlFor="phone"><Input id="phone" value={form.phone} onChange={(e) => setForm({ ...form, phone: e.target.value })} placeholder="(555) 123-4567" /></Field>
            <Button type="submit" className="w-full" loading={create.isPending}>Add customer</Button>
          </form>
        </Card>
      </div>

      <Modal open={!!editing} onClose={() => setEditing(null)} title="Edit customer">
        {editing && (
          <form onSubmit={(e) => { e.preventDefault(); update.mutate(editing); }} className="space-y-4">
            <Field label="Name"><Input value={editing.name} onChange={(e) => setEditing({ ...editing, name: e.target.value })} required /></Field>
            <Field label="Email"><Input type="email" value={editing.email} onChange={(e) => setEditing({ ...editing, email: e.target.value })} /></Field>
            <Field label="Phone"><Input value={editing.phone} onChange={(e) => setEditing({ ...editing, phone: e.target.value })} /></Field>
            <Field label="Notes"><Input value={editing.notes} onChange={(e) => setEditing({ ...editing, notes: e.target.value })} /></Field>
            <div className="flex justify-end gap-2">
              <Button type="button" variant="secondary" onClick={() => setEditing(null)}>Cancel</Button>
              <Button type="submit" loading={update.isPending}>Save changes</Button>
            </div>
          </form>
        )}
      </Modal>

      <Modal open={intakeOpen} onClose={() => setIntakeOpen(false)} title="Request info from homeowner">
        <p className="mb-4 text-sm text-gray-600">
          We&apos;ll email them a secure link to fill in their contact and property details.
          Submitting it creates their profile automatically — no account needed.
        </p>
        <form onSubmit={(e) => { e.preventDefault(); requestInfo.mutate(); }} className="space-y-4">
          <Field label="Homeowner email"><Input type="email" value={intake.email} onChange={(e) => setIntake({ ...intake, email: e.target.value })} required placeholder="homeowner@example.com" /></Field>
          <Field label="Message (optional)"><Input value={intake.message} onChange={(e) => setIntake({ ...intake, message: e.target.value })} placeholder="Hi! Please share your details for the roof inspection." /></Field>
          <div className="flex justify-end gap-2">
            <Button type="button" variant="secondary" onClick={() => setIntakeOpen(false)}>Cancel</Button>
            <Button type="submit" loading={requestInfo.isPending}>Send request</Button>
          </div>
        </form>
      </Modal>
    </div>
  );
}
