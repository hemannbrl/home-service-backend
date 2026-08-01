"use client";

import { QueryCache, QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { useState } from "react";
import { AuthProvider } from "@/lib/auth";
import { toApiError } from "@/lib/api";
import { ErrorBoundary } from "./error-boundary";
import { ToastProvider, notifyGlobal } from "./toast";

export function Providers({ children }: { children: React.ReactNode }) {
  const [queryClient] = useState(
    () =>
      new QueryClient({
        // Safety net: any query that fails with a server/network error surfaces a
        // toast instead of a blank screen. 401 is handled by the axios interceptor;
        // 4xx are typically shown inline by the owning component.
        queryCache: new QueryCache({
          onError: (err) => {
            const e = toApiError(err);
            if (e.status === 401 || e.status === 403) return;
            if (!e.status || e.status >= 500) notifyGlobal(e.detail, "error");
          },
        }),
        defaultOptions: {
          queries: {
            staleTime: 30_000,
            retry: 1,
            refetchOnWindowFocus: false,
          },
        },
      }),
  );

  return (
    <ErrorBoundary>
      <QueryClientProvider client={queryClient}>
        <ToastProvider>
          <AuthProvider>{children}</AuthProvider>
        </ToastProvider>
      </QueryClientProvider>
    </ErrorBoundary>
  );
}
