"use client";

import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { endpoints } from "@/lib/endpoints";
import { toApiError } from "@/lib/api";
import { Badge, Button, Card, Input, Label, Select } from "@/components/ui";
import { useToast } from "@/components/toast";
import { quoteStatusLabel } from "@/lib/quote-status";

/** The quote for THIS inspection, managed inline. Line items here become the
 *  quote (separate from the report). Editable until sent. */
export function QuotePanel({
  orgId,
  inspectionId,
  customerId,
  locked,
}: {
  orgId: string;
  inspectionId: string;
  customerId: string;
  locked: boolean;
}) {
  const qc = useQueryClient();
  const toast = useToast();
  const [msg, setMsg] = useState<string | null>(null);
  const [line, setLine] = useState({ catalog_item: "", description: "", quantity: "1", unit_price: "0.00" });
  const [tax, setTax] = useState<string | null>(null);

  const { data: quote } = useQuery({
    queryKey: ["inspection-quote", orgId, inspectionId],
    queryFn: () => endpoints.getInspectionQuote(orgId, inspectionId),
  });
  const { data: catalog } = useQuery({ queryKey: ["catalog", orgId], queryFn: () => endpoints.listCatalog(orgId) });
  const refetch = () => qc.invalidateQueries({ queryKey: ["inspection-quote", orgId, inspectionId] });
  const fail = (e: unknown) => setMsg(toApiError(e).detail);

  const create = useMutation({
    mutationFn: () => endpoints.createQuote(orgId, { customer: customerId, inspection: inspectionId }),
    onSuccess: refetch,
    onError: fail,
  });
  const addLine = useMutation({
    mutationFn: () =>
      endpoints.addLineItem(
        orgId,
        quote!.id,
        line.catalog_item
          ? { catalog_item: line.catalog_item, quantity: line.quantity }
          : { description: line.description, quantity: line.quantity, unit_price: line.unit_price },
      ),
    onSuccess: () => { setLine({ catalog_item: "", description: "", quantity: "1", unit_price: "0.00" }); refetch(); },
    onError: fail,
  });
  const saved = () => {
    qc.invalidateQueries({ queryKey: ["quotes", orgId] }); // reflect on the Quotes page
    toast.notify("Quote saved — it's on the Quotes page.", "success");
  };
  const saveTax = useMutation({
    mutationFn: () => endpoints.updateQuoteTax(orgId, quote!.id, tax ?? "0"),
    onSuccess: () => { setTax(null); refetch(); saved(); },
    onError: fail,
  });
  // The quote persists as you edit it (each line item + tax); "Save quote" commits
  // any pending tax change and confirms it's saved / visible on the Quotes page.
  function saveQuote() {
    if (tax !== null && tax !== quote?.tax_rate) saveTax.mutate();
    else saved();
  }
  const removeLine = useMutation({
    mutationFn: (lineItemId: string) => endpoints.removeLineItem(orgId, quote!.id, lineItemId),
    onSuccess: refetch,
    onError: fail,
  });
  const send = useMutation({
    mutationFn: () => endpoints.sendQuote(orgId, quote!.id),
    onSuccess: (q) => { setMsg(q.public_url ? `Quote sent — client link: ${q.public_url}` : "Quote sent."); refetch(); },
    onError: fail,
  });

  const canEdit = !!quote && quote.status === "draft" && !locked;

  return (
    <Card className="mt-4">
      <div className="mb-1 flex items-center justify-between gap-2">
        <h2 className="text-lg font-semibold">Quote</h2>
        {quote && <Badge status={quote.status}>{quoteStatusLabel(quote.status)}</Badge>}
      </div>
      <p className="mb-3 text-sm text-gray-500">
        Priced follow-up work — <strong>separate from the report</strong>. The client approves it from a secure link.
      </p>
      {msg && <p className="mb-2 break-all text-sm text-gray-600">{msg}</p>}

      {!quote ? (
        <div>
          <p className="mb-2 text-sm text-gray-500">No quote yet for this inspection.</p>
          <Button variant="secondary" onClick={() => create.mutate()} disabled={create.isPending || locked}>
            + Start a quote
          </Button>
        </div>
      ) : (
        <>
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
                  <td className="py-2 text-right tabular-nums">{li.quantity}</td>
                  <td className="py-2 text-right tabular-nums">{li.unit_price}</td>
                  <td className="py-2 text-right tabular-nums">{li.line_total}</td>
                  {canEdit && (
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
              {quote.line_items.length === 0 && (
                <tr><td colSpan={4} className="py-3 text-center text-gray-400">No line items yet.</td></tr>
              )}
            </tbody>
            <tfoot className="tabular-nums">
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
                <td className="py-1 text-right font-semibold">{quote.currency} {quote.total}</td>
              </tr>
            </tfoot>
          </table>

          {canEdit && (
            <div className="mt-4 space-y-4 border-t border-gray-100 pt-4">
              {/* Editable tax rate (draft only) — committed on Save */}
              <div className="w-40">
                <Label htmlFor="tax">Tax rate (0–1)</Label>
                <Input
                  id="tax"
                  value={tax ?? quote.tax_rate}
                  onChange={(e) => setTax(e.target.value)}
                  placeholder="0.08"
                />
              </div>

              {/* Add line item — from catalog or custom */}
              <form
                onSubmit={(e) => { e.preventDefault(); addLine.mutate(); }}
                className="space-y-2"
              >
                <Label>Add line item</Label>
                <Select
                  value={line.catalog_item}
                  onChange={(e) => {
                    const item = (catalog ?? []).find((c) => c.id === e.target.value);
                    setLine({
                      catalog_item: e.target.value,
                      description: item ? item.name : line.description,
                      quantity: line.quantity,
                      unit_price: item ? item.unit_price : line.unit_price,
                    });
                  }}
                >
                  <option value="">Custom item…</option>
                  {(catalog ?? []).map((c) => (
                    <option key={c.id} value={c.id}>{c.name} — {c.unit_price}/{c.unit}</option>
                  ))}
                </Select>
                <div className="grid gap-2 md:grid-cols-4">
                  <Input
                    className="md:col-span-2"
                    placeholder="Description"
                    value={line.description}
                    onChange={(e) => setLine({ ...line, description: e.target.value })}
                    disabled={!!line.catalog_item}
                    required={!line.catalog_item}
                  />
                  <Input placeholder="Qty" value={line.quantity} onChange={(e) => setLine({ ...line, quantity: e.target.value })} />
                  <Input
                    placeholder="Unit price"
                    value={line.unit_price}
                    onChange={(e) => setLine({ ...line, unit_price: e.target.value })}
                    disabled={!!line.catalog_item}
                  />
                </div>
                <Button type="submit" disabled={addLine.isPending}>Add line item</Button>
                {!!line.catalog_item && (
                  <p className="text-[11px] text-gray-400">Price comes from your catalog.</p>
                )}
              </form>

              <div className="flex flex-wrap gap-2">
                <Button variant="secondary" onClick={saveQuote} disabled={saveTax.isPending}>
                  {saveTax.isPending ? "Saving…" : "Save quote"}
                </Button>
                <Button
                  onClick={() => send.mutate()}
                  disabled={send.isPending || quote.line_items.length === 0}
                >
                  Send quote to client
                </Button>
              </div>
              <p className="text-[11px] text-gray-400">
                <strong>Save</strong> keeps it as a draft on the Quotes page. <strong>Send</strong> emails the client a
                secure approve/decline link.
              </p>
            </div>
          )}
        </>
      )}
    </Card>
  );
}
