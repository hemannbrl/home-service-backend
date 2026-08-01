"use client";

import { useState } from "react";
import Link from "next/link";
import { MailCheck } from "lucide-react";
import { endpoints } from "@/lib/endpoints";
import { toApiError } from "@/lib/api";
import { Button, Field, Input } from "@/components/ui";
import { AuthShell } from "@/components/auth-shell";

export default function ForgotPasswordPage() {
  const [email, setEmail] = useState("");
  const [sent, setSent] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function onSubmit(e: React.FormEvent) {
    e.preventDefault();
    setBusy(true);
    setError(null);
    try {
      await endpoints.requestPasswordReset(email);
      setSent(true);
    } catch (err) {
      setError(toApiError(err).detail);
    } finally {
      setBusy(false);
    }
  }

  if (sent)
    return (
      <AuthShell>
        <div className="mx-auto mb-3 w-fit rounded-full bg-emerald-50 p-3 text-emerald-600"><MailCheck className="h-6 w-6" /></div>
        <h1 className="text-2xl font-semibold tracking-tight">Check your email</h1>
        <p className="mb-6 mt-1 text-sm text-gray-500">
          If an account exists for <strong>{email}</strong>, we&apos;ve sent a link to reset your password.
        </p>
        <Link href="/login" className="text-sm font-medium text-brand hover:underline">Back to sign in</Link>
      </AuthShell>
    );

  return (
    <AuthShell>
      <h1 className="text-2xl font-semibold tracking-tight">Reset your password</h1>
      <p className="mb-6 mt-1 text-sm text-gray-500">Enter your email and we&apos;ll send you a reset link.</p>
      <form onSubmit={onSubmit} className="space-y-4" noValidate>
        <Field label="Email" htmlFor="email">
          <Input id="email" type="email" autoComplete="email" value={email} onChange={(e) => setEmail(e.target.value)} required />
        </Field>
        {error && <p className="text-sm text-red-600">{error}</p>}
        <Button type="submit" size="lg" className="w-full" loading={busy}>Send reset link</Button>
      </form>
      <p className="mt-6 text-center text-sm text-gray-500">
        Remembered it?{" "}
        <Link href="/login" className="font-medium text-brand hover:underline">Sign in</Link>
      </p>
    </AuthShell>
  );
}
