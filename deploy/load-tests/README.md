# Load tests (k6)

Exercises the throughput hotspots called out in `DEPLOYMENT.md`:

| Script | Simulates |
|---|---|
| `public-report.js` | Public report page + signed asset access (portal traffic) |
| `inspection-list.js` | Authenticated search across many inspections |

Run against **staging**, never production:

```bash
# install: https://k6.io/docs/get-started/installation/
BASE_URL=https://staging.example.com k6 run deploy/load-tests/public-report.js
```

Set `REPORT_TOKEN` / `API_TOKEN` / `ORG_ID` env vars as each script documents.
Watch the Grafana dashboards (queue depth, p95 latency, PDF render time) while these
run, and set autoscaling thresholds / resource limits from the results.
