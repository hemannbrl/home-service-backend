"use client";

import { createContext, useCallback, useContext, useEffect, useState } from "react";
import { clsx } from "./clsx";

type Toast = { id: number; message: string; tone: "success" | "error" | "info" };
type ToastApi = { notify: (message: string, tone?: Toast["tone"]) => void };

const ToastContext = createContext<ToastApi | null>(null);

let counter = 0;

// Bridge so non-React code (e.g. the global query-error handler) can raise a toast.
let globalNotify: ToastApi["notify"] | null = null;
let lastGlobal = "";
export function notifyGlobal(message: string, tone: Toast["tone"] = "error") {
  // De-dupe bursts of the same message (e.g. several failing queries at once).
  if (message === lastGlobal) return;
  lastGlobal = message;
  setTimeout(() => { lastGlobal = ""; }, 1500);
  globalNotify?.(message, tone);
}

export function ToastProvider({ children }: { children: React.ReactNode }) {
  const [toasts, setToasts] = useState<Toast[]>([]);

  const notify = useCallback((message: string, tone: Toast["tone"] = "info") => {
    const id = ++counter;
    setToasts((t) => [...t, { id, message, tone }]);
    setTimeout(() => setToasts((t) => t.filter((x) => x.id !== id)), 4000);
  }, []);

  useEffect(() => { globalNotify = notify; return () => { globalNotify = null; }; }, [notify]);

  return (
    <ToastContext.Provider value={{ notify }}>
      {children}
      <div className="fixed bottom-4 right-4 z-50 flex flex-col gap-2">
        {toasts.map((t) => (
          <div
            key={t.id}
            className={clsx(
              "rounded-md px-4 py-2 text-sm text-white shadow-lg",
              t.tone === "success" && "bg-green-600",
              t.tone === "error" && "bg-red-600",
              t.tone === "info" && "bg-gray-800",
            )}
          >
            {t.message}
          </div>
        ))}
      </div>
    </ToastContext.Provider>
  );
}

export function useToast(): ToastApi {
  const ctx = useContext(ToastContext);
  // Non-throwing fallback so components work even outside the provider (e.g. tests).
  return ctx ?? { notify: () => {} };
}
