"use client";

import { useParams } from "next/navigation";
import { useQuery } from "@tanstack/react-query";
import { ClipboardCheck, FileText, ReceiptText, DollarSign, TrendingUp, Star } from "lucide-react";
import { endpoints } from "@/lib/endpoints";
import { Card, PageHeader, Skeleton } from "@/components/ui";

export default function AnalyticsPage() {
  const { orgId } = useParams<{ orgId: string }>();
  const { data, isLoading } = useQuery({ queryKey: ["analytics", orgId], queryFn: () => endpoints.getAnalytics(orgId) });
  const { data: reviews } = useQuery({ queryKey: ["reviews", orgId], queryFn: () => endpoints.getReviews(orgId) });

  const tiles = [
    { label: "Inspections", value: data?.inspections.total ?? 0, sub: `${data?.inspections.last_30_days ?? 0} in 30 days`, icon: ClipboardCheck, color: "text-brand bg-brand/10" },
    { label: "Reports published", value: data?.reports_published ?? 0, icon: FileText, color: "text-blue-600 bg-blue-50" },
    { label: "Quote approval", value: `${data?.quotes.approval_rate ?? 0}%`, sub: `${data?.quotes.approved ?? 0}/${data?.quotes.sent ?? 0} approved`, icon: TrendingUp, color: "text-emerald-600 bg-emerald-50" },
    { label: "Approved revenue", value: `$${Number(data?.revenue.approved_total ?? 0).toLocaleString()}`, icon: DollarSign, color: "text-amber-600 bg-amber-50" },
  ];

  const funnel = data
    ? [
        { label: "Inspections", n: data.funnel.inspections, icon: ClipboardCheck },
        { label: "Reports published", n: data.funnel.reports_published, icon: FileText },
        { label: "Quotes sent", n: data.funnel.quotes_sent, icon: ReceiptText },
        { label: "Quotes approved", n: data.funnel.quotes_approved, icon: DollarSign },
      ]
    : [];
  const funnelMax = Math.max(1, ...funnel.map((f) => f.n));

  return (
    <div>
      <PageHeader title="Analytics" subtitle="How your inspections convert into approved work." />

      <div className="grid grid-cols-2 gap-4 lg:grid-cols-4">
        {tiles.map((t) => {
          const Icon = t.icon;
          return (
            <Card key={t.label} className="flex items-center gap-4">
              <div className={`flex h-11 w-11 items-center justify-center rounded-xl ${t.color}`}><Icon className="h-5 w-5" /></div>
              <div>
                {isLoading ? <Skeleton className="h-7 w-14" /> : <div className="text-2xl font-semibold tracking-tight">{t.value}</div>}
                <div className="text-xs text-gray-500">{t.label}</div>
                {t.sub && <div className="text-[11px] text-gray-400">{t.sub}</div>}
              </div>
            </Card>
          );
        })}
      </div>

      {reviews && (
        <div className="mt-6">
          <h2 className="mb-3 flex items-center gap-2 font-semibold"><Star className="h-4 w-4 text-amber-400" /> Reviews</h2>
          <Card>
            {reviews.summary.count === 0 ? (
              <p className="text-sm text-gray-500">No reviews yet. Use “Request review” on a completed inspection.</p>
            ) : (
              <>
                <div className="mb-3 flex items-center gap-2">
                  <span className="text-3xl font-semibold">{reviews.summary.average}</span>
                  <div className="flex">{[1, 2, 3, 4, 5].map((n) => <Star key={n} className={`h-4 w-4 ${n <= Math.round(reviews.summary.average ?? 0) ? "fill-amber-400 text-amber-400" : "text-gray-300"}`} />)}</div>
                  <span className="text-sm text-gray-500">({reviews.summary.count})</span>
                </div>
                <div className="space-y-2">
                  {reviews.reviews.slice(0, 5).map((r) => (
                    <div key={r.id} className="rounded-lg bg-gray-50 p-3 text-sm">
                      <div className="flex">{[1, 2, 3, 4, 5].map((n) => <Star key={n} className={`h-3.5 w-3.5 ${n <= r.rating ? "fill-amber-400 text-amber-400" : "text-gray-300"}`} />)}</div>
                      {r.body && <p className="mt-1 text-gray-700">{r.body}</p>}
                      <p className="mt-0.5 text-xs text-gray-400">{r.author_name || "Customer"}</p>
                    </div>
                  ))}
                </div>
              </>
            )}
          </Card>
        </div>
      )}

      <div className="mt-6">
        <h2 className="mb-3 font-semibold">Conversion funnel</h2>
        <Card className="space-y-3">
          {isLoading ? (
            [0, 1, 2, 3].map((i) => <Skeleton key={i} className="h-8 w-full" />)
          ) : (
            funnel.map((f) => {
              const Icon = f.icon;
              return (
                <div key={f.label} className="flex items-center gap-3">
                  <div className="flex w-40 shrink-0 items-center gap-2 text-sm text-gray-600"><Icon className="h-4 w-4 text-gray-400" /> {f.label}</div>
                  <div className="h-6 flex-1 rounded-md bg-gray-100">
                    <div className="flex h-6 items-center justify-end rounded-md bg-brand px-2 text-xs font-medium text-white" style={{ width: `${Math.max(8, (f.n / funnelMax) * 100)}%` }}>{f.n}</div>
                  </div>
                </div>
              );
            })
          )}
        </Card>
      </div>
    </div>
  );
}
