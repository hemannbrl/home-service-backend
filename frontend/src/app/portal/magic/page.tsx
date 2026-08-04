"use client";

import { useEffect, useRef, useState } from "react";
import Link from "next/link";
import { endpoints } from "@/lib/endpoints";
import { toApiError } from "@/lib/api";
import { Spinner } from "@/components/ui";
import { AuthShell } from "@/components/auth-shell";

export default function MagicVerifyPage() {
  const [error, setError] = useState<string | null>(null);
  const ran = useRef(false);

  useEffect(() => {
    if (ran.current) return; // single-use token — don't double-consume under StrictMode
    ran.current = true;
    const token = new URLSearchParams(window.location.search).get("token");
    // eslint-disable-next-line react-hooks/set-state-in-effect -- intentional guarded one-shot / server-state sync
    if (!token) { setError("This sign-in link is invalid."); return; }
    endpoints
      .verifyMagicLink(token)
      // Full navigation so the auth provider re-reads the new session cookie.
      .then(() => window.location.assign("/portal"))
      .catch((err) => setError(toApiError(err).detail));
  }, []);

  if (error)
    return (
      <AuthShell>
        <h1 className="text-2xl font-semibold tracking-tight">Sign-in link problem</h1>
        <p className="mb-6 mt-1 text-sm text-gray-500">{error}</p>
        <Link href="/portal/login" className="text-sm font-medium text-brand hover:underline">Request a new link</Link>
      </AuthShell>
    );

  return (
    <main className="flex min-h-screen flex-col items-center justify-center gap-3 text-gray-500">
      <Spinner className="h-6 w-6" />
      <p className="text-sm">Signing you in…</p>
    </main>
  );
}
