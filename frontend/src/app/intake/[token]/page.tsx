"use client";

import { useState } from "react";
import { useParams } from "next/navigation";
import { useMutation, useQuery } from "@tanstack/react-query";
import { ClipboardCheck, CheckCircle2 } from "lucide-react";
import { endpoints } from "@/lib/endpoints";
import { toApiError } from "@/lib/api";
import { Button, Card, Field, Input, Select, Spinner } from "@/components/ui";

const PROPERTY_TYPES = ["single_family", "multi_family", "condo", "commercial", "industrial", "other"];

export default function IntakePage() {
  const { token } = useParams<{ token: string }>();
  const [form, setForm] = useState({
    name: "", email: "", phone: "", address_line1: "", city: "", state: "",
    postal_code: "", property_type: "single_family", notes: "", preferred_at: "",
  });
  const [done, setDone] = useState(false);

  const { data, isLoading, isError } = useQuery({
    queryKey: ["intake", token],
    queryFn: () => endpoints.publicIntake(token),
    retry: false,
  });

  const submit = useMutation({
    mutationFn: () => endpoints.publicIntakeSubmit(token, form),
    onSuccess: () => setDone(true),
  });

  if (isLoading)
    return <main className="flex min-h-screen items-center justify-center"><Spinner className="h-6 w-6" /></main>;
  if (isError || !data)
    return (
      <main className="flex min-h-screen flex-col items-center justify-center gap-2 px-4 text-center text-gray-500">
        <h1 className="text-lg font-semibold">Link unavailable</h1>
        <p className="text-sm">This request is invalid, expired, or already completed.</p>
      </main>
    );

  if (done)
    return (
      <main className="flex min-h-screen items-center justify-center px-4">
        <Card className="w-full max-w-md text-center">
          <div className="mx-auto mb-3 w-fit rounded-full bg-emerald-50 p-3 text-emerald-600"><CheckCircle2 className="h-6 w-6" /></div>
          <h1 className="text-lg font-semibold">Thank you!</h1>
          <p className="mt-1 text-sm text-gray-500">Your details were sent to {data.organization_name}. They&apos;ll be in touch to schedule your inspection.</p>
        </Card>
      </main>
    );

  return (
    <main className="min-h-screen bg-gray-50 py-10">
      <div className="mx-auto max-w-md px-4">
        <div className="mb-6 text-center">
          <div className="mx-auto mb-2 w-fit rounded-xl bg-brand/10 p-2.5 text-brand"><ClipboardCheck className="h-6 w-6" /></div>
          <h1 className="text-xl font-semibold">{data.organization_name}</h1>
          <p className="text-sm text-gray-500">{data.message || "Please share your details so we can schedule your inspection."}</p>
        </div>
        <Card>
          <form onSubmit={(e) => { e.preventDefault(); submit.mutate(); }} className="space-y-4">
            <Field label="Your name"><Input value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} required /></Field>
            <div className="grid grid-cols-2 gap-3">
              <Field label="Email"><Input type="email" value={form.email} onChange={(e) => setForm({ ...form, email: e.target.value })} /></Field>
              <Field label="Phone"><Input value={form.phone} onChange={(e) => setForm({ ...form, phone: e.target.value })} /></Field>
            </div>
            <Field label="Property address"><Input value={form.address_line1} onChange={(e) => setForm({ ...form, address_line1: e.target.value })} required /></Field>
            <div className="grid grid-cols-3 gap-3">
              <Field label="City"><Input value={form.city} onChange={(e) => setForm({ ...form, city: e.target.value })} /></Field>
              <Field label="State"><Input value={form.state} onChange={(e) => setForm({ ...form, state: e.target.value })} /></Field>
              <Field label="ZIP"><Input value={form.postal_code} onChange={(e) => setForm({ ...form, postal_code: e.target.value })} /></Field>
            </div>
            <Field label="Property type">
              <Select value={form.property_type} onChange={(e) => setForm({ ...form, property_type: e.target.value })} className="capitalize">
                {PROPERTY_TYPES.map((t) => <option key={t} value={t}>{t.replace("_", " ")}</option>)}
              </Select>
            </Field>
            <Field label="Preferred date & time (optional)"><Input type="datetime-local" value={form.preferred_at} onChange={(e) => setForm({ ...form, preferred_at: e.target.value })} /></Field>
            <Field label="Anything we should know? (optional)"><Input value={form.notes} onChange={(e) => setForm({ ...form, notes: e.target.value })} /></Field>
            {submit.isError && <p className="text-sm text-red-600">{toApiError(submit.error).detail}</p>}
            <Button type="submit" size="lg" className="w-full" loading={submit.isPending}>Submit</Button>
          </form>
        </Card>
      </div>
    </main>
  );
}
