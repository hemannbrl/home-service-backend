"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import Link from "next/link";
import { ArrowLeft, User as UserIcon, KeyRound } from "lucide-react";
import { useAuth } from "@/lib/auth";
import { endpoints } from "@/lib/endpoints";
import { toApiError } from "@/lib/api";
import { Button, Card, Field, Input, Spinner } from "@/components/ui";
import { PasswordInput, PasswordStrength } from "@/components/password-input";
import { useToast } from "@/components/toast";

export default function AccountPage() {
  const { user, loading, setUser } = useAuth();
  const router = useRouter();
  const toast = useToast();

  const [fullName, setFullName] = useState("");
  const [email, setEmail] = useState("");
  const [emailPw, setEmailPw] = useState("");
  const [profileBusy, setProfileBusy] = useState(false);
  const [profileErr, setProfileErr] = useState<string | null>(null);

  const [currentPw, setCurrentPw] = useState("");
  const [newPw, setNewPw] = useState("");
  const [pwBusy, setPwBusy] = useState(false);
  const [pwErr, setPwErr] = useState<string | null>(null);

  useEffect(() => {
    if (!loading && !user) router.replace("/login");
    // eslint-disable-next-line react-hooks/set-state-in-effect -- intentional guarded one-shot / server-state sync
    if (user) { setFullName(user.full_name); setEmail(user.email); }
  }, [user, loading, router]);

  if (loading || !user)
    return <main className="flex min-h-screen items-center justify-center"><Spinner className="h-6 w-6" /></main>;

  const home = user.has_organizations ? "/app" : "/portal";
  const emailChanged = email.trim().toLowerCase() !== user.email.toLowerCase();

  async function saveProfile(e: React.FormEvent) {
    e.preventDefault();
    setProfileBusy(true); setProfileErr(null);
    try {
      const updated = await endpoints.updateProfile({
        full_name: fullName,
        ...(emailChanged ? { email, current_password: emailPw } : {}),
      });
      setUser(updated);
      setEmailPw("");
      toast.notify("Profile updated", "success");
    } catch (err) {
      const en = toApiError(err);
      setProfileErr(en.fieldErrors?.email?.join(" ") ?? en.fieldErrors?.current_password?.join(" ") ?? en.detail);
    } finally { setProfileBusy(false); }
  }

  async function savePassword(e: React.FormEvent) {
    e.preventDefault();
    setPwBusy(true); setPwErr(null);
    try {
      await endpoints.changePassword({ current_password: currentPw, new_password: newPw });
      setCurrentPw(""); setNewPw("");
      toast.notify("Password updated", "success");
    } catch (err) {
      const en = toApiError(err);
      setPwErr(en.fieldErrors?.current_password?.join(" ") ?? en.fieldErrors?.new_password?.join(" ") ?? en.detail);
    } finally { setPwBusy(false); }
  }

  return (
    <main className="mx-auto max-w-xl px-5 py-10">
      <Link href={home} className="mb-6 inline-flex items-center gap-1 text-sm text-gray-500 hover:text-brand">
        <ArrowLeft className="h-4 w-4" /> Back
      </Link>
      <h1 className="mb-6 text-2xl font-semibold tracking-tight">Account settings</h1>

      <Card className="mb-6">
        <h2 className="mb-4 flex items-center gap-2 font-semibold"><UserIcon className="h-4 w-4 text-brand" /> Profile</h2>
        <form onSubmit={saveProfile} className="space-y-4">
          <Field label="Full name"><Input value={fullName} onChange={(e) => setFullName(e.target.value)} /></Field>
          <Field label="Email"><Input type="email" value={email} onChange={(e) => setEmail(e.target.value)} required /></Field>
          {emailChanged && (
            <Field label="Current password" htmlFor="emailpw">
              <PasswordInput id="emailpw" value={emailPw} onChange={(e) => setEmailPw(e.target.value)} placeholder="Confirm to change email" autoComplete="current-password" />
            </Field>
          )}
          {profileErr && <p className="text-sm text-red-600">{profileErr}</p>}
          <Button type="submit" loading={profileBusy}>Save changes</Button>
        </form>
      </Card>

      <Card>
        <h2 className="mb-4 flex items-center gap-2 font-semibold"><KeyRound className="h-4 w-4 text-brand" /> Password</h2>
        <form onSubmit={savePassword} className="space-y-4">
          <Field label="Current password">
            <PasswordInput value={currentPw} onChange={(e) => setCurrentPw(e.target.value)} autoComplete="current-password" placeholder="Leave blank if you sign in with a link" />
          </Field>
          <Field label="New password">
            <PasswordInput value={newPw} onChange={(e) => setNewPw(e.target.value)} autoComplete="new-password" required minLength={8} />
            <PasswordStrength value={newPw} />
          </Field>
          {pwErr && <p className="text-sm text-red-600">{pwErr}</p>}
          <Button type="submit" loading={pwBusy} disabled={!newPw}>Update password</Button>
        </form>
      </Card>
    </main>
  );
}
