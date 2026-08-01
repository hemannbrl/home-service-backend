"use client";

import { useParams } from "next/navigation";
import Link from "next/link";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { ArrowLeft } from "lucide-react";
import { endpoints } from "@/lib/endpoints";
import { Badge, Button, Card, Spinner } from "@/components/ui";

export default function PortalQuoteDetail() {
  const { quoteId } = useParams<{ quoteId: string }>();
  const qc = useQueryClient();

  const { data: quote, isLoading, isError } = useQuery({
    queryKey: ["portal-quote", quoteId],
    queryFn: () => endpoints.portalQuote(quoteId),
  });

  const respond = useMutation({
    mutationFn: (approve: boolean) => endpoints.portalQuoteRespond(quoteId, approve),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["portal-quote", quoteId] });
      qc.invalidateQueries({ queryKey: ["portal-quotes"] });
    },
  });

  if (isLoading) return <div className="flex justify-center py-20"><Spinner className="h-6 w-6" /></div>;
  if (isError || !quote) return <p className="text-gray-500">This quote is unavailable.</p>;

  const pending = quote.status === "sent";

  return (
    <div className="mx-auto max-w-2xl space-y-6">
      <Link href="/portal/quotes" className="inline-flex items-center gap-1 text-sm text-gray-500 hover:text-brand">
        <ArrowLeft className="h-4 w-4" /> All quotes
      </Link>

      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-semibold">{quote.number}</h1>
          <p className="text-sm text-gray-500">{quote.organization}</p>
        </div>
        <Badge status={quote.status}>{quote.status}</Badge>
      </div>

      <Card>
        <table className="w-full text-sm">
          <thead>
            <tr className="text-left text-gray-500">
              <th className="pb-2">Description</th>
              <th className="pb-2 text-right">Qty</th>
              <th className="pb-2 text-right">Unit</th>
              <th className="pb-2 text-right">Total</th>
            </tr>
          </thead>
          <tbody>
            {quote.line_items.map((li) => (
              <tr key={li.id} className="border-t border-gray-100">
                <td className="py-2">{li.description}</td>
                <td className="py-2 text-right">{li.quantity}</td>
                <td className="py-2 text-right">{li.unit_price}</td>
                <td className="py-2 text-right">{li.line_total}</td>
              </tr>
            ))}
          </tbody>
          <tfoot>
            <tr className="border-t border-gray-200"><td colSpan={3} className="py-1 text-right text-gray-500">Subtotal</td><td className="py-1 text-right">{quote.subtotal}</td></tr>
            <tr><td colSpan={3} className="py-1 text-right text-gray-500">Tax</td><td className="py-1 text-right">{quote.tax_amount}</td></tr>
            <tr><td colSpan={3} className="py-1 text-right font-semibold">Total</td><td className="py-1 text-right font-semibold">{quote.currency} {quote.total}</td></tr>
          </tfoot>
        </table>
      </Card>

      {pending ? (
        <div className="flex gap-2">
          <Button onClick={() => respond.mutate(true)} loading={respond.isPending}>Approve quote</Button>
          <Button variant="secondary" onClick={() => respond.mutate(false)} disabled={respond.isPending}>Decline</Button>
        </div>
      ) : (
        <p className="text-sm text-gray-600">You have {quote.status} this quote.</p>
      )}
    </div>
  );
}
