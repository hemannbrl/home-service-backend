/** @type {import('next').NextConfig} */

// The Django backend origin the Next server proxies to (server-side). Only the
// Next server needs to reach it, so it stays local even behind a public tunnel.
const BACKEND_ORIGIN = process.env.BACKEND_ORIGIN ?? "http://localhost:8001";

const nextConfig = {
  reactStrictMode: true,
  output: "standalone",
  // Proxy the API (and dev media) through the frontend so the whole app is
  // reachable from ONE origin. A homeowner opening a tunnelled link never has to
  // reach the backend directly — Next forwards /api and /_dev_media to Django,
  // which also sidesteps cross-origin CORS/CSRF for the public intake flow.
  async rewrites() {
    return [
      { source: "/api/:path*", destination: `${BACKEND_ORIGIN}/api/:path*` },
      { source: "/_dev_media/:path*", destination: `${BACKEND_ORIGIN}/_dev_media/:path*` },
      { source: "/_dev_upload/:path*", destination: `${BACKEND_ORIGIN}/_dev_upload/:path*` },
    ];
  },
};

export default nextConfig;
