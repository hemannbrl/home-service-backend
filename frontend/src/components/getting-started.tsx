"use client";

import Link from "next/link";
import { useQuery } from "@tanstack/react-query";
import { CheckCircle2, Circle, ArrowRight, Sparkles } from "lucide-react";
import { endpoints } from "@/lib/endpoints";
import { Card } from "./ui";

/** A first-run checklist that guides a new org through initial setup. */
export function GettingStarted({ orgId }: { orgId: string }) {
  const customers = useQuery({ queryKey: ["customers", orgId, ""], queryFn: () => endpoints.listCustomers(orgId) });
  const properties = useQuery({ queryKey: ["properties", orgId, ""], queryFn: () => endpoints.listProperties(orgId) });
  const templates = useQuery({ queryKey: ["templates", orgId], queryFn: () => endpoints.listTemplates(orgId) });
  const inspections = useQuery({ queryKey: ["inspections", orgId], queryFn: () => endpoints.listInspections(orgId) });

  const base = `/app/${orgId}`;
  const steps = [
    { label: "Add a customer", href: `${base}/customers`, done: (customers.data?.length ?? 0) > 0 },
    { label: "Add a property", href: `${base}/properties`, done: (properties.data?.length ?? 0) > 0 },
    { label: "Create & publish a template", href: `${base}/templates`, done: (templates.data ?? []).some((t) => t.versions.some((v) => v.status === "published")) },
    { label: "Run your first inspection", href: `${base}/inspections`, done: (inspections.data?.length ?? 0) > 0 },
  ];

  const loading = customers.isLoading || properties.isLoading || templates.isLoading || inspections.isLoading;
  const doneCount = steps.filter((s) => s.done).length;
  if (loading || doneCount === steps.length) return null; // hide once complete

  return (
    <Card className="mb-6 border-brand/20 bg-gradient-to-br from-brand/5 to-transparent">
      <div className="mb-3 flex items-center justify-between">
        <div className="flex items-center gap-2">
          <div className="rounded-lg bg-brand/10 p-1.5 text-brand"><Sparkles className="h-4 w-4" /></div>
          <h2 className="font-semibold">Get started</h2>
        </div>
        <span className="text-sm text-gray-500">{doneCount} of {steps.length} done</span>
      </div>
      <div className="mb-4 h-1.5 w-full overflow-hidden rounded-full bg-gray-200">
        <div className="h-full rounded-full bg-brand transition-all" style={{ width: `${(doneCount / steps.length) * 100}%` }} />
      </div>
      <ol className="space-y-1">
        {steps.map((s, i) => (
          <li key={i}>
            <Link href={s.href} className="group flex items-center gap-3 rounded-lg px-2 py-2 transition hover:bg-white/60">
              {s.done ? <CheckCircle2 className="h-5 w-5 text-emerald-500" /> : <Circle className="h-5 w-5 text-gray-300" />}
              <span className={s.done ? "text-sm text-gray-400 line-through" : "text-sm font-medium text-gray-800"}>
                {i + 1}. {s.label}
              </span>
              {!s.done && <ArrowRight className="ml-auto h-4 w-4 text-gray-300 transition group-hover:translate-x-0.5 group-hover:text-brand" />}
            </Link>
          </li>
        ))}
      </ol>
    </Card>
  );
}
