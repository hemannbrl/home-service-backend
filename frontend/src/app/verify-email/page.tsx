"use client";

import { useEffect, useRef, useState } from "react";
import Link from "next/link";
import { CheckCircle2, XCircle } from "lucide-react";
import { endpoints } from "@/lib/endpoints";
import { toApiError } from "@/lib/api";
import { Spinner } from "@/components/ui";
import { AuthShell } from "@/components/auth-shell";

export default function VerifyEmailPage() {
  const [state, setState] = useState<"loading" | "ok" | "error">("loading");
  const [message, setMessage] = useState("");
  const ran = useRef(false);

  useEffect(() => {
    if (ran.current) return; // single-use token — don't double-consume under StrictMode
    ran.current = true;
    const token = new URLSearchParams(window.location.search).get("token");
    // eslint-disable-next-line react-hooks/set-state-in-effect -- intentional guarded one-shot / server-state sync
    if (!token) { setState("error"); setMessage("This verification link is invalid."); return; }
    endpoints
      .verifyEmail(token)
      .then(() => setState("ok"))
      .catch((err) => { setState("error"); setMessage(toApiError(err).detail); });
  }, []);

  if (state === "loading")
    return <main className="flex min-h-screen flex-col items-center justify-center gap-3 text-gray-500"><Spinner className="h-6 w-6" /><p className="text-sm">Verifying your email…</p></main>;

  return (
    <AuthShell>
      <div className={`mx-auto mb-3 w-fit rounded-full p-3 ${state === "ok" ? "bg-emerald-50 text-emerald-600" : "bg-red-50 text-red-600"}`}>
        {state === "ok" ? <CheckCircle2 className="h-6 w-6" /> : <XCircle className="h-6 w-6" />}
      </div>
      <h1 className="text-2xl font-semibold tracking-tight">{state === "ok" ? "Email verified" : "Couldn't verify"}</h1>
      <p className="mb-6 mt-1 text-sm text-gray-500">
        {state === "ok" ? "Thanks — your email is confirmed. You now have full access." : message}
      </p>
      <Link href="/" className="text-sm font-medium text-brand hover:underline">Continue</Link>
    </AuthShell>
  );
}
