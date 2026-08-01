"use client";

import { forwardRef, useState } from "react";
import { Eye, EyeOff } from "lucide-react";
import { clsx } from "./clsx";

// Password field with a show/hide toggle. Forwards the ref so it works with
// react-hook-form's register().
export const PasswordInput = forwardRef<HTMLInputElement, React.InputHTMLAttributes<HTMLInputElement>>(
  function PasswordInput({ className, ...props }, ref) {
    const [show, setShow] = useState(false);
    return (
      <div className="relative">
        <input
          ref={ref}
          type={show ? "text" : "password"}
          className={clsx(
            "w-full rounded-lg border border-gray-300 bg-white px-3 py-2 pr-10 text-sm text-gray-900 placeholder:text-gray-400 transition focus:border-brand focus:ring-2 focus:ring-brand/30",
            className,
          )}
          {...props}
        />
        <button
          type="button"
          onClick={() => setShow((s) => !s)}
          tabIndex={-1}
          aria-label={show ? "Hide password" : "Show password"}
          className="absolute right-2.5 top-1/2 -translate-y-1/2 text-gray-400 transition hover:text-gray-600"
        >
          {show ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
        </button>
      </div>
    );
  },
);

// Lightweight strength estimate — length + character variety. Mirrors the intent
// of Django's validators (min length, not all-numeric) without shipping a big lib.
export function scorePassword(pw: string): { score: 0 | 1 | 2 | 3 | 4; label: string } {
  if (!pw) return { score: 0, label: "" };
  let score = 0;
  if (pw.length >= 8) score++;
  if (pw.length >= 12) score++;
  if (/[a-z]/.test(pw) && /[A-Z]/.test(pw)) score++;
  if (/\d/.test(pw) && /[^A-Za-z0-9]/.test(pw)) score++;
  if (/^\d+$/.test(pw)) score = Math.min(score, 1); // all-numeric is weak
  const clamped = Math.min(score, 4) as 0 | 1 | 2 | 3 | 4;
  const label = ["", "Weak", "Fair", "Good", "Strong"][clamped];
  return { score: clamped, label };
}

export function PasswordStrength({ value }: { value: string }) {
  const { score, label } = scorePassword(value);
  if (!value) return null;
  const colors = ["", "bg-red-400", "bg-amber-400", "bg-lime-500", "bg-emerald-500"];
  return (
    <div className="mt-1.5">
      <div className="flex gap-1">
        {[1, 2, 3, 4].map((i) => (
          <div key={i} className={clsx("h-1 flex-1 rounded-full", i <= score ? colors[score] : "bg-gray-200")} />
        ))}
      </div>
      <p className="mt-1 text-xs text-gray-500">Password strength: <span className="font-medium">{label}</span></p>
    </div>
  );
}
