// Public report page load test — the highest-traffic unauthenticated surface.
// Usage: BASE_URL=https://staging.example.com REPORT_TOKEN=xxx k6 run public-report.js
import http from "k6/http";
import { check, sleep } from "k6";

const BASE_URL = __ENV.BASE_URL || "http://localhost:3000";
const REPORT_TOKEN = __ENV.REPORT_TOKEN || "";

export const options = {
  stages: [
    { duration: "1m", target: 50 },   // ramp up
    { duration: "3m", target: 200 },  // sustained burst
    { duration: "1m", target: 0 },    // ramp down
  ],
  thresholds: {
    http_req_failed: ["rate<0.01"],           // <1% errors
    http_req_duration: ["p(95)<800"],         // p95 under 800ms
  },
};

export default function () {
  const res = http.get(`${BASE_URL}/api/v1/public/reports/${REPORT_TOKEN}/`);
  check(res, {
    "status is 200": (r) => r.status === 200,
  });
  sleep(1);
}
