"use client";

import Link from "next/link";
import { useQuery } from "@tanstack/react-query";
import { FileText, ArrowRight } from "lucide-react";
import { endpoints } from "@/lib/endpoints";
import { Card, Skeleton, EmptyState } from "@/components/ui";
import { isReportUnread } from "@/lib/portal-unread";

export default function PortalReportsList() {
  const { data: reports, isLoading } = useQuery({ queryKey: ["portal-reports"], queryFn: () => endpoints.portalReports() });

  return (
    <div>
      <h1 className="mb-1 text-2xl font-semibold tracking-tight">Reports</h1>
      <p className="mb-6 text-gray-500">Inspection reports shared with you.</p>
      {isLoading ? (
        <div className="space-y-2">{[0, 1, 2].map((i) => <Skeleton key={i} className="h-16 w-full" />)}</div>
      ) : (reports ?? []).length === 0 ? (
        <EmptyState icon={<FileText className="h-6 w-6" />} title="No reports yet" description="When an inspector shares a report with you, it appears here." />
      ) : (
        <Card className="divide-y divide-gray-100 p-0">
          {reports!.map((r) => {
            const unread = isReportUnread(r.id, r.last_reply_at);
            return (
              <Link key={r.id} href={`/portal/reports/${r.id}`} className="flex items-center justify-between px-5 py-4 transition hover:bg-gray-50">
                <div className="flex min-w-0 items-center gap-2.5">
                  {unread && <span className="h-2 w-2 shrink-0 rounded-full bg-brand" aria-label="Unread reply" />}
                  <div className="min-w-0">
                    <div className={`text-gray-900 ${unread ? "font-semibold" : "font-medium"}`}>{r.property_address || r.reference}</div>
                    <div className="truncate text-sm text-gray-500">
                      {r.organization} · {r.reference}
                      {r.published_at ? ` · ${new Date(r.published_at).toLocaleDateString()}` : ""}
                    </div>
                  </div>
                </div>
                <div className="flex items-center gap-2">
                  {unread && <span className="rounded-full bg-brand/10 px-2 py-0.5 text-xs font-medium text-brand">New reply</span>}
                  <ArrowRight className="h-4 w-4 text-gray-300" />
                </div>
              </Link>
            );
          })}
        </Card>
      )}
    </div>
  );
}
