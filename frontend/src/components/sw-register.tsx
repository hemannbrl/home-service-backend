"use client";

import { useEffect } from "react";

// Registers the service worker so the app is installable and shows a resilient
// shell offline. Only in production builds (dev has HMR/no SW).
export function ServiceWorkerRegister() {
  useEffect(() => {
    if (process.env.NODE_ENV !== "production") return;
    if (typeof navigator === "undefined" || !("serviceWorker" in navigator)) return;
    navigator.serviceWorker.register("/sw.js").catch(() => {});
  }, []);
  return null;
}
