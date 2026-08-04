"use client";

import { useState } from "react";
import { useMutation } from "@tanstack/react-query";
import { MessagesSquare } from "lucide-react";
import { endpoints } from "@/lib/endpoints";
import { Button, Card, Input } from "@/components/ui";

/** Homeowner asks a plain-language question, answered from their own report. */
export function AskReport({ token }: { token: string }) {
  const [question, setQuestion] = useState("");
  const [answer, setAnswer] = useState<string | null>(null);
  const ask = useMutation({
    mutationFn: () => endpoints.publicReportAsk(token, question),
    onSuccess: (r) => setAnswer(r.answer),
  });

  return (
    <Card>
      <h2 className="mb-1 flex items-center gap-2 font-semibold">
        <MessagesSquare className="h-4 w-4 text-brand" /> Ask about your report
      </h2>
      <p className="mb-3 text-sm text-gray-500">
        Not sure what a finding means or how serious it is? Ask in plain language.
      </p>
      <div className="flex gap-2">
        <Input
          placeholder="e.g. How serious is the roof issue?"
          value={question}
          onChange={(e) => setQuestion(e.target.value)}
          onKeyDown={(e) => {
            if (e.key === "Enter" && question.trim()) ask.mutate();
          }}
        />
        <Button onClick={() => ask.mutate()} disabled={!question.trim() || ask.isPending}>
          {ask.isPending ? "Asking…" : "Ask"}
        </Button>
      </div>
      {answer && (
        <div className="mt-3 rounded-lg bg-gray-50 p-3 text-sm text-gray-700">
          {answer}
          <p className="mt-2 text-[11px] text-gray-400">
            AI-generated from your report. For anything important, contact your inspector.
          </p>
        </div>
      )}
    </Card>
  );
}
