"use client";

import { useState } from "react";
import { useParams } from "next/navigation";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { endpoints } from "@/lib/endpoints";
import { toApiError } from "@/lib/api";
import { Badge, Button, Card, Input, Label } from "@/components/ui";
import { quoteStatusLabel } from "@/lib/quote-status";

export default function QuoteDetailPage() {
  const { orgId, quoteId } = useParams<{ orgId: string; quoteId: string }>();
  const qc = useQueryClient();
  const [line, setLine] = useState({ description: "", quantity: "1", unit_price: "0.00" });
  const [tax, setTax] = useState<string | null>(null);
  const [msg, setMsg] = useState<string | null>(null);

  const { data: quote } = useQuery({
    queryKey: ["quote", orgId, quoteId],
    queryFn: () => endpoints.getQuote(orgId, quoteId),
  });

  const addLine = useMutation({
    mutationFn: () => endpoints.addLineItem(orgId, quoteId, line),
    onSuccess: () => {
      setLine({ description: "", quantity: "1", unit_price: "0.00" });
      qc.invalidateQueries({ queryKey: ["quote", orgId, quoteId] });
    },
    onError: (e) => setMsg(toApiError(e).detail),
  });

  const removeLine = useMutation({
    mutationFn: (lineItemId: string) => endpoints.removeLineItem(orgId, quoteId, lineItemId),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["quote", orgId, quoteId] }),
    onError: (e) => setMsg(toApiError(e).detail),
  });

  const updateTax = useMutation({
    mutationFn: () => endpoints.updateQuoteTax(orgId, quoteId, tax ?? "0"),
    onSuccess: () => { setTax(null); qc.invalidateQueries({ queryKey: ["quote", orgId, quoteId] }); },
    onError: (e) => setMsg(toApiError(e).detail),
  });

  const send = useMutation({
    mutationFn: () => endpoints.sendQuote(orgId, quoteId),
    onSuccess: (q) => {
      setMsg(q.public_url ? `Sent. Customer link: ${q.public_url}` : "Sent.");
      qc.invalidateQueries({ queryKey: ["quote", orgId, quoteId] });
    },
    onError: (e) => setMsg(toApiError(e).detail),
  });

  const invoice = useMutation({
    mutationFn: () => endpoints.createInvoice(orgId, quoteId),
    onSuccess: (inv) => setMsg(inv.checkout_url ? `Payment link created: ${inv.checkout_url}` : "Invoice created."),
    onError: (e) => setMsg(toApiError(e).detail),
  });

  if (!quote) return <p className="text-gray-400">Loading…</p>;
  const editable = quote.status === "draft";
  const collectable = quote.status === "approved" || quote.status === "sent";

  return (
    <div className="mx-auto max-w-2xl">
      <div className="mb-4 flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-semibold">{quote.number}</h1>
          {quote.customer_name && <div className="text-sm font-medium text-gray-700">{quote.customer_name}</div>}
          <div className="text-sm text-gray-500">{quote.currency} {quote.total} total</div>
        </div>
        <Badge tone={quote.status === "approved" ? "low" : "info"}>{quoteStatusLabel(quote.status)}</Badge>
      </div>
      {msg && <p className="mb-3 break-all text-sm text-gray-600">{msg}</p>}

      <Card className="mb-4">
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
                {editable && (
                  <td className="py-2 pl-2 text-right">
                    <button
                      type="button"
                      onClick={() => removeLine.mutate(li.id)}
                      disabled={removeLine.isPending}
                      className="text-gray-300 transition hover:text-red-600"
                      title="Remove line item"
                    >
                      ✕
                    </button>
                  </td>
                )}
              </tr>
            ))}
          </tbody>
          <tfoot>
            <tr className="border-t border-gray-200">
              <td colSpan={3} className="py-1 text-right text-gray-500">Subtotal</td>
              <td className="py-1 text-right">{quote.subtotal}</td>
            </tr>
            <tr>
              <td colSpan={3} className="py-1 text-right text-gray-500">Tax</td>
              <td className="py-1 text-right">{quote.tax_amount}</td>
            </tr>
            <tr>
              <td colSpan={3} className="py-1 text-right font-semibold">Total</td>
              <td className="py-1 text-right font-semibold">{quote.total}</td>
            </tr>
          </tfoot>
        </table>
      </Card>

      {editable && (
        <Card className="mb-4">
          <h3 className="mb-2 font-medium">Add line item</h3>
          <form
            onSubmit={(e) => {
              e.preventDefault();
              addLine.mutate();
            }}
            className="grid gap-2 md:grid-cols-4"
          >
            <Input className="md:col-span-2" placeholder="Description" value={line.description} onChange={(e) => setLine({ ...line, description: e.target.value })} required />
            <Input placeholder="Qty" value={line.quantity} onChange={(e) => setLine({ ...line, quantity: e.target.value })} />
            <Input placeholder="Unit price" value={line.unit_price} onChange={(e) => setLine({ ...line, unit_price: e.target.value })} />
            <Button type="submit" className="md:col-span-4" disabled={addLine.isPending}>Add</Button>
          </form>

          <div className="mt-4 flex items-end gap-2 border-t border-gray-100 pt-4">
            <div className="w-40">
              <Label htmlFor="tax">Tax rate (0–1)</Label>
              <Input id="tax" value={tax ?? quote.tax_rate} onChange={(e) => setTax(e.target.value)} placeholder="0.08" />
            </div>
            <Button
              variant="secondary"
              onClick={() => updateTax.mutate()}
              disabled={updateTax.isPending || tax === null || tax === quote.tax_rate}
            >
              Update tax
            </Button>
          </div>
        </Card>
      )}

      <div className="flex flex-wrap gap-2">
        {editable && (
          <Button onClick={() => send.mutate()} disabled={send.isPending || quote.line_items.length === 0}>
            Send to customer
          </Button>
        )}
        {collectable && (
          <Button variant="secondary" onClick={() => invoice.mutate()} loading={invoice.isPending}>
            Collect payment
          </Button>
        )}
      </div>
    </div>
  );
}
