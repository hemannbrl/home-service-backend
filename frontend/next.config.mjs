/** @type {import('next').NextConfig} */

// The Django backend origin the Next server proxies to (server-side). Only the
// Next server needs to reach it, so it stays local even behind a public tunnel.
const BACKEND_ORIGIN = process.env.BACKEND_ORIGIN ?? "http://localhost:8001";

const nextConfig = {
  reactStrictMode: true,
  output: "standalone",
  // Don't 308-redirect trailing slashes: the Django API uses trailing-slash routes,
  // and /api is proxied verbatim by the app/api/[...path] route handler (which needs
  // to receive the path — including the slash — as-is).
  skipTrailingSlashRedirect: true,
  // /api is handled by the route handler (app/api/[...path]/route.ts) so it can
  // preserve trailing slashes. Dev media/upload still go through a rewrite.
  async rewrites() {
    return [
      { source: "/_dev_media/:path*", destination: `${BACKEND_ORIGIN}/_dev_media/:path*` },
      { source: "/_dev_upload/:path*", destination: `${BACKEND_ORIGIN}/_dev_upload/:path*` },
    ];
  },
};

export default nextConfig;
