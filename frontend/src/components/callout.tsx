import { Info, Lightbulb, AlertTriangle } from "lucide-react";
import { clsx } from "./clsx";

type Tone = "info" | "tip" | "warning";

const STYLES: Record<Tone, { wrap: string; icon: React.ReactNode }> = {
  info: { wrap: "border-brand/20 bg-brand/5 text-brand-700", icon: <Info className="h-4 w-4" /> },
  tip: { wrap: "border-amber-200 bg-amber-50 text-amber-800", icon: <Lightbulb className="h-4 w-4" /> },
  warning: { wrap: "border-red-200 bg-red-50 text-red-700", icon: <AlertTriangle className="h-4 w-4" /> },
};

/** Contextual guidance banner used across screens to explain what to do. */
export function Callout({
  tone = "info",
  title,
  children,
  action,
  className,
}: {
  tone?: Tone;
  title?: string;
  children: React.ReactNode;
  action?: React.ReactNode;
  className?: string;
}) {
  const s = STYLES[tone];
  return (
    <div className={clsx("flex items-start gap-3 rounded-xl border px-4 py-3 text-sm", s.wrap, className)}>
      <span className="mt-0.5 shrink-0">{s.icon}</span>
      <div className="flex-1">
        {title && <div className="font-medium">{title}</div>}
        <div className={title ? "mt-0.5 opacity-90" : ""}>{children}</div>
      </div>
      {action && <div className="shrink-0">{action}</div>}
    </div>
  );
}
