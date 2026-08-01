"use client";

import { useState } from "react";
import { useParams } from "next/navigation";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { FileSignature, CheckCircle2 } from "lucide-react";
import { endpoints } from "@/lib/endpoints";
import { toApiError } from "@/lib/api";
import { Button, Card, Field, Input, Spinner } from "@/components/ui";

export default function SignAgreementPage() {
  const { token } = useParams<{ token: string }>();
  const qc = useQueryClient();
  const [name, setName] = useState("");
  const [error, setError] = useState<string | null>(null);

  const { data, isLoading, isError } = useQuery({
    queryKey: ["agreement", token],
    queryFn: () => endpoints.publicAgreement(token),
    retry: false,
  });

  const sign = useMutation({
    mutationFn: () => endpoints.signAgreement(token, name.trim()),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["agreement", token] }),
    onError: (e) => setError(toApiError(e).detail),
  });

  if (isLoading) return <main className="flex min-h-screen items-center justify-center"><Spinner className="h-6 w-6" /></main>;
  if (isError || !data)
    return <main className="flex min-h-screen items-center justify-center px-4 text-center text-gray-500">This agreement link is invalid or expired.</main>;

  return (
    <main className="min-h-screen bg-gray-50 py-10">
      <div className="mx-auto max-w-2xl px-4">
        <div className="mb-6 text-center">
          <div className="mx-auto mb-2 w-fit rounded-xl bg-brand/10 p-2.5 text-brand"><FileSignature className="h-6 w-6" /></div>
          <h1 className="text-xl font-semibold">{data.organization_name}</h1>
          <p className="text-sm text-gray-500">Inspection service agreement</p>
        </div>
        <Card>
          <pre className="max-h-96 overflow-y-auto whitespace-pre-wrap font-sans text-sm leading-relaxed text-gray-700">{data.body}</pre>
          <div className="mt-5 border-t border-gray-100 pt-5">
            {data.signed ? (
              <div className="flex items-center gap-2 text-sm text-emerald-700">
                <CheckCircle2 className="h-5 w-5" /> Signed by <strong>{data.signer_name}</strong>
                {data.signed_at && <> on {new Date(data.signed_at).toLocaleDateString()}</>}
              </div>
            ) : (
              <form onSubmit={(e) => { e.preventDefault(); if (name.trim()) sign.mutate(); }} className="space-y-3">
                <Field label="Type your full name to sign">
                  <Input value={name} onChange={(e) => setName(e.target.value)} placeholder="Jane Homeowner" required />
                </Field>
                {error && <p className="text-sm text-red-600">{error}</p>}
                <Button type="submit" size="lg" className="w-full" loading={sign.isPending} disabled={!name.trim()}>
                  I agree &amp; sign
                </Button>
                <p className="text-center text-xs text-gray-400">Your name, the date, and your IP address are recorded as your signature.</p>
              </form>
            )}
          </div>
        </Card>
      </div>
    </main>
  );
}
