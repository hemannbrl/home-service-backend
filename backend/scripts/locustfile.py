"""Lightweight load test skeleton.

Run against a staging deploy:

    locust -f scripts/locustfile.py --host https://staging.example.com

Focuses on the read-heavy public report portal and the health probe. Extend with
authenticated inspection flows once a seeded test tenant + token are available.
"""
from locust import HttpUser, between, task


class PublicPortalUser(HttpUser):
    wait_time = between(1, 4)

    # Set to a real published-report token in your staging environment.
    token = "REPLACE_WITH_STAGING_TOKEN"

    @task(3)
    def view_report(self):
        self.client.get(f"/api/v1/public/reports/{self.token}/", name="public report")

    @task(1)
    def health(self):
        self.client.get("/health/", name="health")
