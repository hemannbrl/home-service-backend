"use client";

import { useState } from "react";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { z } from "zod";
import { useRouter } from "next/navigation";
import Link from "next/link";
import { useAuth } from "@/lib/auth";
import { Button, Field, Input } from "@/components/ui";
import { PasswordInput, PasswordStrength } from "@/components/password-input";
import { AuthShell } from "@/components/auth-shell";
import { useToast } from "@/components/toast";
import { toApiError } from "@/lib/api";

const schema = z.object({
  fullName: z.string().optional(),
  email: z.string().email("Enter a valid email."),
  password: z.string().min(8, "Use at least 8 characters."),
});
type Values = z.infer<typeof schema>;

export default function RegisterPage() {
  const { register: registerUser } = useAuth();
  const router = useRouter();
  const toast = useToast();
  const [error, setError] = useState<string | null>(null);
  const {
    register,
    handleSubmit,
    watch,
    formState: { errors, isSubmitting },
  } = useForm<Values>({ resolver: zodResolver(schema) });
  const pw = watch("password") ?? "";

  async function onSubmit(values: Values) {
    setError(null);
    try {
      await registerUser(values.email, values.password, values.fullName ?? "");
      router.push("/app");
    } catch (err) {
      const e = toApiError(err);
      // Surface server-side password validator messages inline.
      setError(e.fieldErrors?.password?.join(" ") ?? e.fieldErrors?.email?.join(" ") ?? e.detail);
      toast.notify("Registration failed", "error");
    }
  }

  return (
    <AuthShell>
      <h1 className="text-2xl font-semibold tracking-tight">Create your account</h1>
      <p className="mb-6 mt-1 text-sm text-gray-500">Start running inspections in minutes.</p>
      <form onSubmit={handleSubmit(onSubmit)} className="space-y-4" noValidate>
        <Field label="Full name" htmlFor="name">
          <Input id="name" autoComplete="name" {...register("fullName")} />
        </Field>
        <Field label="Email" htmlFor="email" error={errors.email?.message}>
          <Input id="email" type="email" autoComplete="email" {...register("email")} />
        </Field>
        <Field label="Password" htmlFor="password" error={errors.password?.message}>
          <PasswordInput id="password" autoComplete="new-password" {...register("password")} />
          <PasswordStrength value={pw} />
        </Field>
        {error && <p className="text-sm text-red-600">{error}</p>}
        <Button type="submit" size="lg" className="w-full" loading={isSubmitting}>Create account</Button>
      </form>
      <p className="mt-6 text-center text-sm text-gray-500">
        Already have an account?{" "}
        <Link href="/login" className="font-medium text-brand hover:underline">Sign in</Link>
      </p>
    </AuthShell>
  );
}
