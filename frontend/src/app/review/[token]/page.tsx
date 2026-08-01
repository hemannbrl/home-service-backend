"use client";

import { useState } from "react";
import { useParams } from "next/navigation";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Star, CheckCircle2 } from "lucide-react";
import { endpoints } from "@/lib/endpoints";
import { toApiError } from "@/lib/api";
import { Button, Card, Field, Input, Spinner, Textarea } from "@/components/ui";

export default function PublicReviewPage() {
  const { token } = useParams<{ token: string }>();
  const qc = useQueryClient();
  const [rating, setRating] = useState(0);
  const [hover, setHover] = useState(0);
  const [body, setBody] = useState("");
  const [name, setName] = useState("");
  const [error, setError] = useState<string | null>(null);

  const { data, isLoading, isError } = useQuery({ queryKey: ["review", token], queryFn: () => endpoints.publicReview(token), retry: false });

  const submit = useMutation({
    mutationFn: () => endpoints.submitReview(token, { rating, body, author_name: name }),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["review", token] }),
    onError: (e) => setError(toApiError(e).detail),
  });

  if (isLoading) return <main className="flex min-h-screen items-center justify-center"><Spinner className="h-6 w-6" /></main>;
  if (isError || !data) return <main className="flex min-h-screen items-center justify-center px-4 text-center text-gray-500">This review link is invalid or expired.</main>;

  const done = data.submitted || submit.isSuccess;

  return (
    <main className="flex min-h-screen items-center justify-center bg-gray-50 px-4">
      <Card className="w-full max-w-md text-center">
        {done ? (
          <>
            <div className="mx-auto mb-3 w-fit rounded-full bg-emerald-50 p-3 text-emerald-600"><CheckCircle2 className="h-6 w-6" /></div>
            <h1 className="text-xl font-semibold">Thank you!</h1>
            <p className="mt-1 text-sm text-gray-500">Your feedback for {data.organization_name} was submitted.</p>
          </>
        ) : (
          <>
            <h1 className="text-xl font-semibold">Rate {data.organization_name}</h1>
            <p className="mb-4 mt-1 text-sm text-gray-500">How was your experience?</p>
            <div className="mb-4 flex justify-center gap-1">
              {[1, 2, 3, 4, 5].map((n) => (
                <button key={n} type="button" onMouseEnter={() => setHover(n)} onMouseLeave={() => setHover(0)} onClick={() => setRating(n)}>
                  <Star className={`h-9 w-9 transition ${n <= (hover || rating) ? "fill-amber-400 text-amber-400" : "text-gray-300"}`} />
                </button>
              ))}
            </div>
            <form onSubmit={(e) => { e.preventDefault(); if (rating) submit.mutate(); }} className="space-y-3 text-left">
              <Field label="Your name (optional)"><Input value={name} onChange={(e) => setName(e.target.value)} /></Field>
              <Field label="Comments (optional)"><Textarea value={body} onChange={(e) => setBody(e.target.value)} rows={3} /></Field>
              {error && <p className="text-sm text-red-600">{error}</p>}
              <Button type="submit" size="lg" className="w-full" loading={submit.isPending} disabled={!rating}>Submit review</Button>
            </form>
          </>
        )}
      </Card>
    </main>
  );
}
