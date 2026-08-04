"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import Link from "next/link";
import { CheckCircle2 } from "lucide-react";
import { endpoints } from "@/lib/endpoints";
import { toApiError } from "@/lib/api";
import { Button, Field } from "@/components/ui";
import { PasswordInput, PasswordStrength } from "@/components/password-input";
import { AuthShell } from "@/components/auth-shell";

export default function ResetPasswordPage() {
  const router = useRouter();
  const [creds, setCreds] = useState<{ uid: string; token: string } | null>(null);
  const [password, setPassword] = useState("");
  const [confirm, setConfirm] = useState("");
  const [done, setDone] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const p = new URLSearchParams(window.location.search);
    const uid = p.get("uid"), token = p.get("token");
    // eslint-disable-next-line react-hooks/set-state-in-effect -- intentional guarded one-shot / server-state sync
    if (uid && token) setCreds({ uid, token });
  }, []);

  async function onSubmit(e: React.FormEvent) {
    e.preventDefault();
    if (!creds) return;
    if (password !== confirm) { setError("Passwords don't match."); return; }
    setBusy(true);
    setError(null);
    try {
      await endpoints.confirmPasswordReset({ ...creds, password });
      setDone(true);
    } catch (err) {
      const en = toApiError(err);
      setError(en.fieldErrors?.password?.join(" ") ?? en.detail);
    } finally {
      setBusy(false);
    }
  }

  if (done)
    return (
      <AuthShell>
        <div className="mx-auto mb-3 w-fit rounded-full bg-emerald-50 p-3 text-emerald-600"><CheckCircle2 className="h-6 w-6" /></div>
        <h1 className="text-2xl font-semibold tracking-tight">Password updated</h1>
        <p className="mb-6 mt-1 text-sm text-gray-500">You can now sign in with your new password.</p>
        <Button size="lg" className="w-full" onClick={() => router.push("/login")}>Sign in</Button>
      </AuthShell>
    );

  if (creds === null)
    return (
      <AuthShell>
        <h1 className="text-2xl font-semibold tracking-tight">Invalid link</h1>
        <p className="mb-6 mt-1 text-sm text-gray-500">This password reset link is missing or malformed.</p>
        <Link href="/forgot-password" className="text-sm font-medium text-brand hover:underline">Request a new link</Link>
      </AuthShell>
    );

  return (
    <AuthShell>
      <h1 className="text-2xl font-semibold tracking-tight">Choose a new password</h1>
      <p className="mb-6 mt-1 text-sm text-gray-500">Make it strong and memorable.</p>
      <form onSubmit={onSubmit} className="space-y-4" noValidate>
        <Field label="New password" htmlFor="password">
          <PasswordInput id="password" autoComplete="new-password" value={password} onChange={(e) => setPassword(e.target.value)} required minLength={8} />
          <PasswordStrength value={password} />
        </Field>
        <Field label="Confirm password" htmlFor="confirm">
          <PasswordInput id="confirm" autoComplete="new-password" value={confirm} onChange={(e) => setConfirm(e.target.value)} required />
        </Field>
        {error && <p className="text-sm text-red-600">{error}</p>}
        <Button type="submit" size="lg" className="w-full" loading={busy}>Reset password</Button>
      </form>
    </AuthShell>
  );
}
