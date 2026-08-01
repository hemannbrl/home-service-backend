"use client";

import Link from "next/link";
import { useQuery } from "@tanstack/react-query";
import { ReceiptText, ArrowRight } from "lucide-react";
import { endpoints } from "@/lib/endpoints";
import { Badge, Card, Skeleton, EmptyState } from "@/components/ui";

export default function PortalQuotesList() {
  const { data: quotes, isLoading } = useQuery({ queryKey: ["portal-quotes"], queryFn: () => endpoints.portalQuotes() });

  return (
    <div>
      <h1 className="mb-1 text-2xl font-semibold tracking-tight">Quotes</h1>
      <p className="mb-6 text-gray-500">Estimates from your inspectors — review and approve.</p>
      {isLoading ? (
        <div className="space-y-2">{[0, 1, 2].map((i) => <Skeleton key={i} className="h-16 w-full" />)}</div>
      ) : (quotes ?? []).length === 0 ? (
        <EmptyState icon={<ReceiptText className="h-6 w-6" />} title="No quotes yet" description="Quotes from your inspectors will appear here." />
      ) : (
        <Card className="divide-y divide-gray-100 p-0">
          {quotes!.map((q) => (
            <Link key={q.id} href={`/portal/quotes/${q.id}`} className="flex items-center justify-between px-5 py-4 transition hover:bg-gray-50">
              <div>
                <div className="font-medium text-gray-900">{q.number}</div>
                <div className="text-sm text-gray-500">{q.organization} · {q.currency} {q.total}</div>
              </div>
              <div className="flex items-center gap-3">
                <Badge status={q.status}>{q.status}</Badge>
                <ArrowRight className="h-4 w-4 text-gray-300" />
              </div>
            </Link>
          ))}
        </Card>
      )}
    </div>
  );
}
