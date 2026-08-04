import axios, { AxiosError } from "axios";

// Default to a same-origin relative path so requests flow through the Next
// rewrite proxy (see next.config.mjs) to the backend. This keeps the app on a
// single origin — one tunnel exposes everything and there's no cross-origin
// CORS/CSRF to configure. Override with NEXT_PUBLIC_API_URL for an absolute URL.
export const API_URL = process.env.NEXT_PUBLIC_API_URL ?? "/api/v1";

/**
 * Shared axios instance. Uses Django session auth over cookies, so every request
 * sends credentials and unsafe methods carry the CSRF token from the csrftoken
 * cookie (seeded once by GET /auth/csrf/).
 */
export const api = axios.create({
  baseURL: API_URL,
  withCredentials: true,
  headers: { "Content-Type": "application/json" },
  xsrfCookieName: "hsi_csrftoken",
  xsrfHeaderName: "X-CSRFToken",
  // Axios v1 omits the XSRF header on cross-origin requests unless this is set.
  // The SPA and API run on different ports in dev (and possibly in prod), so the
  // Django CSRF token must be attached explicitly.
  withXSRFToken: true,
});

// Session-expiry handling: if an authenticated request comes back 401 (session
// died mid-use), send the user to the right login with a return path. The
// /auth/me probe is exempt — a 401 there just means "not logged in yet".
// Endpoints where a 401 is expected/handled by the caller (login probe, auth
// flows) and must NOT trigger a redirect. Authenticated endpoints like
// /auth/profile or /auth/change-password are deliberately absent, so a real
// session expiry there still redirects.
const NO_REDIRECT_401 = [
  "/auth/me", "/auth/login", "/auth/register", "/auth/csrf",
  "/auth/magic-link/verify", "/auth/password-reset", "/auth/verify-email",
];

api.interceptors.response.use(
  (r) => r,
  (error: AxiosError) => {
    const status = error.response?.status;
    const url = error.config?.url ?? "";
    if (status === 401 && typeof window !== "undefined" && !NO_REDIRECT_401.some((p) => url.includes(p))) {
      const path = window.location.pathname;
      const onAuthPage = /\/(login|register)(\/|$)/.test(path);
      if (!onAuthPage) {
        const isPortal = path.startsWith("/portal");
        const loginPath = isPortal ? "/portal/login" : "/login";
        const next = encodeURIComponent(path + window.location.search);
        window.location.assign(`${loginPath}?next=${next}`);
      }
    }
    return Promise.reject(error);
  },
);

let csrfReady = false;

export async function ensureCsrf(): Promise<void> {
  if (csrfReady) return;
  await api.get("/auth/csrf/");
  csrfReady = true;
}

export type ApiError = {
  status?: number;
  detail: string;
  fieldErrors?: Record<string, string[]>;
};

export function toApiError(err: unknown): ApiError {
  if (err instanceof AxiosError) {
    if (!err.response) {
      return { status: 0, detail: "Network error — check your connection and try again." };
    }
    if (err.response.status === 429) {
      return { status: 429, detail: "Too many attempts. Please wait a moment and try again." };
    }
    const data = err.response?.data as
      | { detail?: string; [k: string]: unknown }
      | undefined;
    const fieldErrors: Record<string, string[]> = {};
    if (data && typeof data === "object") {
      for (const [key, value] of Object.entries(data)) {
        if (key !== "detail" && Array.isArray(value)) {
          fieldErrors[key] = value.map(String);
        }
      }
    }
    return {
      status: err.response?.status,
      detail: data?.detail ?? err.message ?? "Something went wrong.",
      fieldErrors: Object.keys(fieldErrors).length ? fieldErrors : undefined,
    };
  }
  return { detail: "Something went wrong." };
}
