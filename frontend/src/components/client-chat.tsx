"use client";

import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { CheckCircle2, Send } from "lucide-react";
import { endpoints } from "@/lib/endpoints";
import { toApiError } from "@/lib/api";
import { Button, Modal, Spinner } from "@/components/ui";

// Two-way conversation with the client on a published report. The inspector's
// reply emails the client a fresh link so they can read it and respond, keeping
// the loop going.
export function ClientChat({
  orgId,
  inspectionId,
  reference,
  open,
  onClose,
}: {
  orgId: string;
  inspectionId: string;
  reference: string;
  open: boolean;
  onClose: () => void;
}) {
  const qc = useQueryClient();
  const [draft, setDraft] = useState("");

  const { data, isLoading } = useQuery({
    queryKey: ["messages", orgId, inspectionId],
    queryFn: () => endpoints.getInspectionMessages(orgId, inspectionId),
    enabled: open,
    refetchInterval: open ? 8000 : false,
  });

  const send = useMutation({
    mutationFn: () => endpoints.postInspectionMessage(orgId, inspectionId, draft.trim()),
    onSuccess: () => {
      setDraft("");
      qc.invalidateQueries({ queryKey: ["messages", orgId, inspectionId] });
      qc.invalidateQueries({ queryKey: ["inspections", orgId] });
    },
  });

  const messages = data?.messages ?? [];
  const fmt = (iso: string) =>
    new Date(iso).toLocaleString(undefined, { month: "short", day: "numeric", hour: "2-digit", minute: "2-digit" });

  return (
    <Modal open={open} onClose={onClose} title={`Messages · ${reference}`}>
      {data?.receipt_confirmed_at && (
        <div className="mb-3 flex items-center gap-1.5 text-sm text-emerald-700">
          <CheckCircle2 className="h-4 w-4" /> Client confirmed receipt · {fmt(data.receipt_confirmed_at)}
        </div>
      )}

      <div className="mb-3 max-h-80 space-y-2 overflow-y-auto rounded-lg bg-gray-50 p-3">
        {isLoading ? (
          <div className="flex justify-center py-6"><Spinner className="h-5 w-5" /></div>
        ) : messages.length === 0 ? (
          <p className="py-6 text-center text-sm text-gray-500">No messages yet. Say hello to your client.</p>
        ) : (
          messages.map((m) => {
            const mine = m.author_role === "inspector";
            return (
              <div key={m.id} className={`flex ${mine ? "justify-end" : "justify-start"}`}>
                <div className={`max-w-[80%] rounded-2xl px-3 py-2 text-sm ${mine ? "bg-brand text-white" : "bg-white text-gray-800 ring-1 ring-gray-200"}`}>
                  <div className="whitespace-pre-wrap">{m.body}</div>
                  <div className={`mt-1 text-[11px] ${mine ? "text-white/70" : "text-gray-400"}`}>
                    {mine ? "You" : m.author_name || "Client"} · {fmt(m.created_at)}
                  </div>
                </div>
              </div>
            );
          })
        )}
      </div>

      {send.isError && <p className="mb-2 text-sm text-red-600">{toApiError(send.error).detail}</p>}
      <form
        onSubmit={(e) => { e.preventDefault(); if (draft.trim()) send.mutate(); }}
        className="flex items-end gap-2"
      >
        <textarea
          value={draft}
          onChange={(e) => setDraft(e.target.value)}
          placeholder="Reply to your client…"
          rows={2}
          className="flex-1 resize-none rounded-lg border border-gray-300 px-3 py-2 text-sm focus:border-brand focus:outline-none focus:ring-1 focus:ring-brand"
        />
        <Button type="submit" loading={send.isPending} disabled={!draft.trim()}>
          <Send className="h-4 w-4" /> Send
        </Button>
      </form>
      <p className="mt-2 text-xs text-gray-400">Sending emails the client a link to read your reply and respond.</p>
    </Modal>
  );
}
