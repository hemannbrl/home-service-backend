"use client";

import { useState } from "react";
import { MailWarning } from "lucide-react";
import { useAuth } from "@/lib/auth";
import { endpoints } from "@/lib/endpoints";
import { useToast } from "@/components/toast";

// Shown to signed-in users whose email isn't verified yet, with a resend action.
export function VerifyBanner() {
  const { user } = useAuth();
  const toast = useToast();
  const [busy, setBusy] = useState(false);

  if (!user || user.email_verified) return null;

  async function resend() {
    setBusy(true);
    try {
      await endpoints.resendVerification();
      toast.notify("Verification email sent — check your inbox.", "success");
    } catch {
      toast.notify("Couldn't send right now. Try again shortly.", "error");
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="flex flex-wrap items-center justify-between gap-2 border-b border-amber-200 bg-amber-50 px-5 py-2.5 text-sm text-amber-800">
      <span className="flex items-center gap-2">
        <MailWarning className="h-4 w-4" />
        Please verify your email (<strong>{user.email}</strong>) to unlock everything.
      </span>
      <button onClick={resend} disabled={busy} className="font-medium underline hover:no-underline disabled:opacity-50">
        {busy ? "Sending…" : "Resend link"}
      </button>
    </div>
  );
}
