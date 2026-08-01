"use client";

import { useParams } from "next/navigation";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { endpoints } from "@/lib/endpoints";
import { Badge, Button, Card } from "@/components/ui";

type PublicQuote = {
  number: string;
  status: string;
  customer_name?: string;
  currency: string;
  subtotal: string;
  tax_amount: string;
  total: string;
  notes: string;
  line_items: Array<{ id: string; description: string; quantity: string; unit_price: string; line_total: string }>;
};

export default function PublicQuotePage() {
  const { token } = useParams<{ token: string }>();
  const qc = useQueryClient();

  const { data, isLoading, isError } = useQuery<PublicQuote>({
    queryKey: ["public-quote", token],
    queryFn: () => endpoints.publicQuote(token) as Promise<PublicQuote>,
    retry: false,
  });

  const respond = useMutation({
    mutationFn: (approve: boolean) => endpoints.publicQuoteRespond(token, approve),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["public-quote", token] }),
  });

  if (isLoading) return <main className="flex min-h-screen items-center justify-center text-gray-400">Loading…</main>;
  if (isError || !data)
    return (
      <main className="flex min-h-screen items-center justify-center px-4 text-center text-gray-500">
        This quote link is invalid or no longer available.
      </main>
    );

  const decided = data.status !== "sent";

  return (
    <main className="mx-auto max-w-2xl px-4 py-8">
      <div className="mb-4 flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-semibold">Quote {data.number}</h1>
          {data.customer_name && <p className="text-sm text-gray-500">Prepared for {data.customer_name}</p>}
        </div>
        <Badge tone={data.status === "approved" ? "low" : data.status === "declined" ? "high" : "info"}>
          {data.status}
        </Badge>
      </div>

      <Card className="mb-4">
        <table className="w-full text-sm">
          <tbody>
            {data.line_items.map((li) => (
              <tr key={li.id} className="border-t border-gray-100 first:border-0">
                <td className="py-2">{li.description}</td>
                <td className="py-2 text-right text-gray-500">{li.quantity} × {li.unit_price}</td>
                <td className="py-2 text-right">{li.line_total}</td>
              </tr>
            ))}
          </tbody>
        </table>
        <div className="mt-3 border-t border-gray-200 pt-2 text-right">
          <div className="text-sm text-gray-500">Subtotal {data.subtotal} · Tax {data.tax_amount}</div>
          <div className="text-lg font-semibold">Total {data.currency} {data.total}</div>
        </div>
      </Card>

      {!decided ? (
        <div className="flex gap-2">
          <Button onClick={() => respond.mutate(true)} disabled={respond.isPending}>Approve quote</Button>
          <Button variant="secondary" onClick={() => respond.mutate(false)} disabled={respond.isPending}>Decline</Button>
        </div>
      ) : (
        <p className="text-sm text-gray-600">
          You have {data.status} this quote. Thank you.
        </p>
      )}
    </main>
  );
}
