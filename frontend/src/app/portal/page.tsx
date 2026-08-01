"use client";

import Link from "next/link";
import { useQuery } from "@tanstack/react-query";
import { FileText, ReceiptText, ClipboardCheck, ArrowRight, Building2, Compass } from "lucide-react";
import { endpoints } from "@/lib/endpoints";
import { Card, Badge, Skeleton, EmptyState } from "@/components/ui";
import { isReportUnread } from "@/lib/portal-unread";

export default function PortalOverview() {
  const { data: summary, isLoading } = useQuery({ queryKey: ["portal-summary"], queryFn: () => endpoints.portalSummary() });
  const { data: reports } = useQuery({ queryKey: ["portal-reports"], queryFn: () => endpoints.portalReports() });
  const { data: quotes } = useQuery({ queryKey: ["portal-quotes"], queryFn: () => endpoints.portalQuotes() });

  const tiles = [
    { label: "Reports", value: summary?.counts.reports ?? 0, icon: FileText, href: "/portal/reports", color: "text-brand bg-brand/10" },
    { label: "Quotes", value: summary?.counts.quotes ?? 0, icon: ReceiptText, href: "/portal/quotes", color: "text-emerald-600 bg-emerald-50" },
    { label: "Inspections", value: summary?.counts.inspections ?? 0, icon: ClipboardCheck, href: "/portal/reports", color: "text-blue-600 bg-blue-50" },
  ];

  return (
    <div className="space-y-8">
      <div>
        <h1 className="text-2xl font-semibold tracking-tight">
          {isLoading ? <Skeleton className="h-8 w-48" /> : `Hi, ${summary?.name?.split(" ")[0] ?? "there"}`}
        </h1>
        <p className="mt-1 text-gray-500">Your inspections, reports, and quotes — all in one place.</p>
      </div>

      <div className="grid grid-cols-3 gap-4">
        {tiles.map((t) => {
          const Icon = t.icon;
          return (
            <Link key={t.label} href={t.href}>
              <Card className="flex items-center gap-4 transition hover:shadow-soft">
                <div className={`flex h-11 w-11 items-center justify-center rounded-xl ${t.color}`}><Icon className="h-5 w-5" /></div>
                <div>
                  <div className="text-2xl font-semibold tracking-tight">{t.value}</div>
                  <div className="text-xs text-gray-500">{t.label}</div>
                </div>
              </Card>
            </Link>
          );
        })}
      </div>

      {/* Connected inspectors */}
      <section>
        <h2 className="mb-3 font-semibold">Your inspectors</h2>
        {(summary?.organizations ?? []).length === 0 ? (
          <Card>
            <div className="flex items-center justify-between gap-3">
              <p className="text-sm text-gray-500">You&apos;re not connected to any inspectors yet.</p>
              <Link href="/portal/explore" className="flex items-center gap-1 text-sm font-medium text-brand hover:underline">
                <Compass className="h-4 w-4" /> Explore
              </Link>
            </div>
          </Card>
        ) : (
          <div className="grid gap-3 sm:grid-cols-2">
            {summary!.organizations.map((o) => (
              <Card key={o.id} className="flex items-center gap-3">
                <div className="flex h-10 w-10 items-center justify-center rounded-lg bg-gray-100 text-gray-500"><Building2 className="h-5 w-5" /></div>
                <div>
                  <div className="font-medium">{o.name}</div>
                  <div className="text-xs capitalize text-gray-500">{o.trade_type?.replace("_", " ") || "Service"}</div>
                </div>
              </Card>
            ))}
          </div>
        )}
      </section>

      {/* Recent reports */}
      <section>
        <div className="mb-3 flex items-center justify-between">
          <h2 className="font-semibold">Recent reports</h2>
          <Link href="/portal/reports" className="flex items-center gap-1 text-sm text-brand hover:underline">View all <ArrowRight className="h-3.5 w-3.5" /></Link>
        </div>
        {reports === undefined ? (
          <Skeleton className="h-16 w-full" />
        ) : reports.length === 0 ? (
          <EmptyState icon={<FileText className="h-6 w-6" />} title="No reports yet" description="Your inspection reports will appear here." />
        ) : (
          <Card className="divide-y divide-gray-100 p-0">
            {reports.slice(0, 4).map((r) => {
              const unread = isReportUnread(r.id, r.last_reply_at);
              return (
                <Link key={r.id} href={`/portal/reports/${r.id}`} className="flex items-center justify-between px-5 py-3.5 transition hover:bg-gray-50">
                  <div className="flex min-w-0 items-center gap-2.5">
                    {unread && <span className="h-2 w-2 shrink-0 rounded-full bg-brand" />}
                    <div className="min-w-0">
                      <div className={`text-gray-900 ${unread ? "font-semibold" : "font-medium"}`}>{r.property_address || r.reference}</div>
                      <div className="truncate text-sm text-gray-500">{r.organization} · {r.reference}</div>
                    </div>
                  </div>
                  {unread ? <span className="rounded-full bg-brand/10 px-2 py-0.5 text-xs font-medium text-brand">New reply</span> : <ArrowRight className="h-4 w-4 text-gray-300" />}
                </Link>
              );
            })}
          </Card>
        )}
      </section>

      {/* Recent quotes */}
      {(quotes ?? []).length > 0 && (
        <section>
          <div className="mb-3 flex items-center justify-between">
            <h2 className="font-semibold">Recent quotes</h2>
            <Link href="/portal/quotes" className="flex items-center gap-1 text-sm text-brand hover:underline">View all <ArrowRight className="h-3.5 w-3.5" /></Link>
          </div>
          <Card className="divide-y divide-gray-100 p-0">
            {quotes!.slice(0, 4).map((q) => (
              <Link key={q.id} href={`/portal/quotes/${q.id}`} className="flex items-center justify-between px-5 py-3.5 transition hover:bg-gray-50">
                <div>
                  <div className="font-medium text-gray-900">{q.number}</div>
                  <div className="text-sm text-gray-500">{q.organization} · {q.currency} {q.total}</div>
                </div>
                <Badge status={q.status}>{q.status}</Badge>
              </Link>
            ))}
          </Card>
        </section>
      )}
    </div>
  );
}
