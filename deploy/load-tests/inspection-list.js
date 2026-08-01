// Authenticated inspection-list/search load test.
// Usage: BASE_URL=... API_TOKEN=xxx ORG_ID=uuid k6 run inspection-list.js
import http from "k6/http";
import { check, sleep } from "k6";

const BASE_URL = __ENV.BASE_URL || "http://localhost:8001";
const API_TOKEN = __ENV.API_TOKEN || "";
const ORG_ID = __ENV.ORG_ID || "";

export const options = {
  stages: [
    { duration: "1m", target: 30 },
    { duration: "3m", target: 100 },
    { duration: "1m", target: 0 },
  ],
  thresholds: {
    http_req_failed: ["rate<0.01"],
    http_req_duration: ["p(95)<1000"],
  },
};

const params = { headers: { Authorization: `Bearer ${API_TOKEN}` } };

export default function () {
  const res = http.get(`${BASE_URL}/api/v1/${ORG_ID}/inspections/?status=published`, params);
  check(res, { "status is 200": (r) => r.status === 200 });
  sleep(1);
}
