"use client";

import { useState } from "react";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { z } from "zod";
import { useRouter } from "next/navigation";
import Link from "next/link";
import { Wand2, MailCheck } from "lucide-react";
import { useAuth } from "@/lib/auth";
import { endpoints } from "@/lib/endpoints";
import { toApiError } from "@/lib/api";
import { Button, Field, Input } from "@/components/ui";
import { PasswordInput } from "@/components/password-input";
import { AuthShell } from "@/components/auth-shell";

const schema = z.object({
  email: z.string().email("Enter a valid email."),
  password: z.string().min(1, "Password is required."),
});
type Values = z.infer<typeof schema>;

export default function PortalLoginPage() {
  const { login } = useAuth();
  const router = useRouter();
  const [error, setError] = useState<string | null>(null);
  const [mode, setMode] = useState<"password" | "magic">("magic");
  const [magicEmail, setMagicEmail] = useState("");
  const [magicBusy, setMagicBusy] = useState(false);
  const [magicSent, setMagicSent] = useState(false);
  const { register, handleSubmit, formState: { errors, isSubmitting } } = useForm<Values>({ resolver: zodResolver(schema) });

  async function onSubmit(values: Values) {
    setError(null);
    try {
      await login(values.email, values.password);
      const next = new URLSearchParams(window.location.search).get("next");
      const safeNext = next && next.startsWith("/") && !next.startsWith("//") ? next : null;
      router.push(safeNext ?? "/portal");
    } catch (err) {
      setError(toApiError(err).detail);
    }
  }

  async function sendMagic(e: React.FormEvent) {
    e.preventDefault();
    setMagicBusy(true);
    setError(null);
    try {
      await endpoints.requestMagicLink(magicEmail);
      setMagicSent(true);
    } catch (err) {
      setError(toApiError(err).detail);
    } finally {
      setMagicBusy(false);
    }
  }

  return (
    <AuthShell>
      <h1 className="text-2xl font-semibold tracking-tight">Homeowner portal</h1>
      <p className="mb-6 mt-1 text-sm text-gray-500">View your reports, quotes, and messages.</p>

      {magicSent ? (
        <div className="rounded-xl bg-emerald-50 p-4 text-center">
          <MailCheck className="mx-auto mb-2 h-6 w-6 text-emerald-600" />
          <p className="text-sm text-gray-700">
            Check <strong>{magicEmail}</strong> for a sign-in link. It expires in 30 minutes.
          </p>
        </div>
      ) : mode === "magic" ? (
        <>
          <form onSubmit={sendMagic} className="space-y-4" noValidate>
            <Field label="Email">
              <Input type="email" autoComplete="email" value={magicEmail} onChange={(e) => setMagicEmail(e.target.value)} required placeholder="you@example.com" />
            </Field>
            {error && <p className="text-sm text-red-600">{error}</p>}
            <Button type="submit" size="lg" className="w-full" loading={magicBusy}>
              <Wand2 className="h-4 w-4" /> Email me a sign-in link
            </Button>
          </form>
          <p className="mt-3 text-center text-xs text-gray-400">
            No password needed — we&apos;ll email you a one-tap link.
          </p>
          <button onClick={() => { setMode("password"); setError(null); }} className="mt-4 w-full text-center text-sm text-brand hover:underline">
            Sign in with a password instead
          </button>
        </>
      ) : (
        <>
          <form onSubmit={handleSubmit(onSubmit)} className="space-y-4" noValidate>
            <Field label="Email" htmlFor="email" error={errors.email?.message}>
              <Input id="email" type="email" autoComplete="email" {...register("email")} />
            </Field>
            <Field label="Password" htmlFor="password" error={errors.password?.message}>
              <PasswordInput id="password" autoComplete="current-password" {...register("password")} />
            </Field>
            <div className="flex justify-end">
              <Link href="/forgot-password" className="text-sm text-brand hover:underline">Forgot password?</Link>
            </div>
            {error && <p className="text-sm text-red-600">{error}</p>}
            <Button type="submit" size="lg" className="w-full" loading={isSubmitting}>Sign in</Button>
          </form>
          <button onClick={() => { setMode("magic"); setError(null); }} className="mt-4 flex w-full items-center justify-center gap-1.5 text-center text-sm text-brand hover:underline">
            <Wand2 className="h-4 w-4" /> Email me a sign-in link instead
          </button>
        </>
      )}

      <p className="mt-6 text-center text-sm text-gray-500">
        New here?{" "}
        <Link href="/portal/register" className="font-medium text-brand hover:underline">Create an account</Link>
      </p>
      <p className="mt-2 text-center text-xs text-gray-400">
        Are you an inspector?{" "}
        <Link href="/login" className="hover:underline">Staff sign in</Link>
      </p>
    </AuthShell>
  );
}
