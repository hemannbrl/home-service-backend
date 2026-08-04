import { NextRequest, NextResponse } from "next/server";

// Proxy /api/* to the Django backend, preserving the EXACT path (including the
// trailing slash), method, headers, cookies, query, and body.
//
// Why a route handler instead of a next.config rewrite: Next 16's rewrites strip
// the trailing slash off the proxied path, which breaks Django's trailing-slash
// routes on POST (APPEND_SLASH can't redirect a POST). This handler forwards the
// request verbatim, so the app works with a plain `next dev` — no cross-origin
// workaround needed. In production the edge (Caddy) routes /api before it reaches
// Next, so this is effectively a dev / `next start` convenience.

const BACKEND_ORIGIN = process.env.BACKEND_ORIGIN ?? "http://localhost:8001";

async function proxy(req: NextRequest) {
  const url = new URL(req.url);
  const target = `${BACKEND_ORIGIN}${url.pathname}${url.search}`;

  const headers = new Headers(req.headers);
  headers.delete("host");
  headers.delete("connection");

  const init: RequestInit = { method: req.method, headers, redirect: "manual" };
  if (req.method !== "GET" && req.method !== "HEAD") {
    init.body = await req.arrayBuffer();
  }

  const resp = await fetch(target, init);
  const body = await resp.arrayBuffer();

  const out = new Headers(resp.headers);
  // fetch has already decoded the body; drop encoding/length so the browser
  // doesn't try to re-decode. Set-Cookie is re-added below (undici merges it).
  out.delete("content-encoding");
  out.delete("content-length");
  out.delete("transfer-encoding");
  out.delete("set-cookie");

  const res = new NextResponse(body, { status: resp.status, headers: out });
  for (const cookie of resp.headers.getSetCookie?.() ?? []) {
    res.headers.append("set-cookie", cookie);
  }
  return res;
}

export const GET = proxy;
export const POST = proxy;
export const PUT = proxy;
export const PATCH = proxy;
export const DELETE = proxy;
export const OPTIONS = proxy;
export const HEAD = proxy;
