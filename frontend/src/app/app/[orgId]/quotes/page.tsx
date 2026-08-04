"use client";

import { useState } from "react";
import Link from "next/link";
import { useParams, useRouter } from "next/navigation";
import { useMutation, useQuery } from "@tanstack/react-query";
import { ReceiptText, Plus, ArrowRight } from "lucide-react";
import { endpoints } from "@/lib/endpoints";
import { toApiError } from "@/lib/api";
import { Badge, Button, Card, EmptyState, Field, Input, PageHeader, Select, Skeleton } from "@/components/ui";
import { Callout } from "@/components/callout";
import { useToast } from "@/components/toast";
import { quoteStatusLabel } from "@/lib/quote-status";

export default function QuotesPage() {
  const { orgId } = useParams<{ orgId: string }>();
  const router = useRouter();
  const toast = useToast();
  const [customer, setCustomer] = useState("");
  const [taxRate, setTaxRate] = useState("0.00");

  const { data: quotes, isLoading } = useQuery({ queryKey: ["quotes", orgId], queryFn: () => endpoints.listQuotes(orgId) });
  const { data: customers } = useQuery({ queryKey: ["customers", orgId, ""], queryFn: () => endpoints.listCustomers(orgId) });

  const create = useMutation({
    mutationFn: () => endpoints.createQuote(orgId, { customer, tax_rate: taxRate }),
    onSuccess: (q) => { toast.notify("Quote created — add line items", "success"); router.push(`/app/${orgId}/quotes/${q.id}`); },
    onError: (e) => toast.notify(toApiError(e).detail, "error"),
  });

  return (
    <div>
      <PageHeader title="Quotes" subtitle="Turn inspection findings into priced follow-up work." />
      <Callout className="mb-5">
        Create a quote for a customer, add line items with prices, then <strong>send</strong> it — they approve or
        decline from a secure link. Money uses two-decimal amounts and totals recompute automatically.
      </Callout>

      <div className="grid gap-6 md:grid-cols-3">
        <div className="md:col-span-2">
          {isLoading ? (
            <div className="space-y-2">{[0, 1].map((i) => <Skeleton key={i} className="h-14 w-full" />)}</div>
          ) : (quotes ?? []).length === 0 ? (
            <EmptyState icon={<ReceiptText className="h-6 w-6" />} title="No quotes yet" description="Create your first quote using the form." />
          ) : (
            <Card className="divide-y divide-gray-100 p-0">
              {quotes!.map((q) => (
                <Link key={q.id} href={`/app/${orgId}/quotes/${q.id}`} className="group flex items-center justify-between gap-3 px-5 py-4 transition hover:bg-gray-50">
                  <div className="min-w-0">
                    <div className="truncate font-medium text-gray-900">{q.customer_name || "Customer"}</div>
                    <div className="mt-0.5 flex flex-wrap items-center gap-x-2 gap-y-0.5 text-xs text-gray-400">
                      <span className="font-mono">{q.number}</span>
                      <span>· {q.line_items?.length ?? 0} item{(q.line_items?.length ?? 0) === 1 ? "" : "s"}</span>
                      {q.valid_until && <span>· valid to {new Date(q.valid_until).toLocaleDateString(undefined, { month: "short", day: "numeric" })}</span>}
                      {Number(q.total) === 0 && <span className="font-medium text-amber-600">· needs pricing</span>}
                    </div>
                  </div>
                  <div className="flex shrink-0 items-center gap-3">
                    <div className="text-right">
                      <div className="font-semibold tabular-nums text-gray-900">{q.currency} {Number(q.total).toLocaleString(undefined, { minimumFractionDigits: 2 })}</div>
                    </div>
                    <Badge status={q.status}>{quoteStatusLabel(q.status)}</Badge>
                    <ArrowRight className="h-4 w-4 text-gray-300 transition group-hover:translate-x-0.5 group-hover:text-brand" />
                  </div>
                </Link>
              ))}
            </Card>
          )}
        </div>

        <Card className="h-fit">
          <h2 className="mb-4 flex items-center gap-2 font-semibold"><Plus className="h-4 w-4 text-brand" /> New quote</h2>
          <form onSubmit={(e) => { e.preventDefault(); create.mutate(); }} className="space-y-4">
            <Field label="Customer" htmlFor="cust">
              <Select id="cust" value={customer} onChange={(e) => setCustomer(e.target.value)} required>
                <option value="">Select…</option>
                {(customers ?? []).map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}
              </Select>
            </Field>
            <Field label="Tax rate (0–1)" htmlFor="tax"><Input id="tax" value={taxRate} onChange={(e) => setTaxRate(e.target.value)} placeholder="0.08" /></Field>
            <Button type="submit" className="w-full" loading={create.isPending} disabled={!customer}>Create quote</Button>
          </form>
        </Card>
      </div>
    </div>
  );
}
