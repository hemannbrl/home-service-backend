"use client";

import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Sparkles } from "lucide-react";
import { endpoints } from "@/lib/endpoints";
import { Button, Card, Input, Label } from "@/components/ui";
import { useToast } from "@/components/toast";

/** Org-level AI controls: a kill switch and a monthly spend cap, with usage. */
export function AISettings({ orgId }: { orgId: string }) {
  const qc = useQueryClient();
  const toast = useToast();
  const [budget, setBudget] = useState<string | null>(null); // dollars, while editing

  const { data } = useQuery({ queryKey: ["ai-settings", orgId], queryFn: () => endpoints.getAISettings(orgId) });
  const save = useMutation({
    mutationFn: (body: { enabled?: boolean; monthly_budget_cents?: number }) =>
      endpoints.updateAISettings(orgId, body),
    onSuccess: (d) => {
      setBudget(null);
      qc.setQueryData(["ai-settings", orgId], d);
      toast.notify("AI settings saved", "success");
    },
  });

  if (!data) return null;
  const budgetDollars = (data.monthly_budget_cents / 100).toFixed(2);
  const spendDollars = (data.spend_this_month_cents / 100).toFixed(2);

  return (
    <Card>
      <h2 className="mb-3 flex items-center gap-2 font-semibold"><Sparkles className="h-4 w-4 text-brand" /> AI</h2>
      <div className="space-y-4">
        <label className="flex items-center gap-2 text-sm text-gray-700">
          <input
            type="checkbox"
            checked={data.enabled}
            onChange={(e) => save.mutate({ enabled: e.target.checked })}
          />
          AI features enabled for this organization
        </label>
        <div>
          <Label htmlFor="budget">Monthly budget (USD — 0 means unlimited)</Label>
          <div className="flex gap-2">
            <Input
              id="budget"
              value={budget ?? budgetDollars}
              onChange={(e) => setBudget(e.target.value)}
              placeholder="0.00"
            />
            <Button
              variant="secondary"
              onClick={() =>
                save.mutate({
                  monthly_budget_cents: Math.max(0, Math.round(parseFloat((budget ?? budgetDollars) || "0") * 100)),
                })
              }
              disabled={save.isPending || budget === null}
            >
              Save
            </Button>
          </div>
          <p className="mt-1 text-xs text-gray-500">
            Spent this month: ${spendDollars}
            {data.monthly_budget_cents ? ` of $${budgetDollars}` : ""}
          </p>
        </div>
      </div>
    </Card>
  );
}
