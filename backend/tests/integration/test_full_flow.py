"""End-to-end flow through the public API: template → inspection → report → portal.

Exercises the real HTTP surface the frontend uses, proving the phases compose.
"""
import pytest

pytestmark = pytest.mark.django_db

TEMPLATE = {
    "name": "Roof Inspection",
    "industry": "roofing",
    "schema": {
        "sections": [
            {
                "key": "exterior",
                "title": "Exterior",
                "fields": [
                    {"key": "roof_ok", "type": "boolean", "label": "Roof OK?", "required": True},
                    {"key": "notes", "type": "long_text", "label": "Notes"},
                ],
            }
        ]
    },
}


def test_full_inspection_to_public_report(api_client, make_user, make_org, django_capture_on_commit_callbacks):
    owner = make_user(email="owner@example.com")
    org = make_org(owner)
    api_client.force_authenticate(owner)
    base = f"/api/v1/organizations/{org.id}"

    # 1. Create + publish a template.
    version_id = api_client.post(f"{base}/templates/", TEMPLATE, format="json").json()["id"]
    publish = api_client.post(f"{base}/template-versions/{version_id}/publish/")
    assert publish.status_code == 200

    # 2. Customer + property.
    customer_id = api_client.post(f"{base}/customers/", {"name": "Jane"}, format="json").json()["id"]
    property_id = api_client.post(
        f"{base}/properties/",
        {"customer": customer_id, "address_line1": "1 Main St"},
        format="json",
    ).json()["id"]

    # 3. Inspection.
    inspection_id = api_client.post(
        f"{base}/inspections/",
        {"property": property_id, "template_version": version_id},
        format="json",
    ).json()["id"]

    # 4. Fill required response + a finding.
    api_client.put(
        f"{base}/inspections/{inspection_id}/responses/",
        {"field_key": "roof_ok", "value": True},
        format="json",
    )
    api_client.post(
        f"{base}/inspections/{inspection_id}/findings/",
        {"title": "Missing shingles", "severity": "high", "recommended_action": "Repair"},
        format="json",
    )

    # 5. Submit → review → approve.
    with django_capture_on_commit_callbacks(execute=True):
        assert api_client.post(f"{base}/inspections/{inspection_id}/submit/").status_code == 200
    assert api_client.post(f"{base}/inspections/{inspection_id}/review/").status_code == 200
    with django_capture_on_commit_callbacks(execute=True):
        assert api_client.post(f"{base}/inspections/{inspection_id}/approve/").status_code == 200

    # 6. Generate the report (PDF renders eagerly via the on-commit hook).
    with django_capture_on_commit_callbacks(execute=True):
        report = api_client.post(f"{base}/inspections/{inspection_id}/reports/").json()
    report_id = report["id"]

    # 7. Publish the report and capture the public link.
    published = api_client.post(f"{base}/reports/{report_id}/publish/").json()
    public_url = published["public_url"]
    token = public_url.rstrip("/").rsplit("/", 1)[-1]

    # 8. The customer views it with no account.
    api_client.force_authenticate(user=None)
    public = api_client.get(f"/api/v1/public/reports/{token}/")
    assert public.status_code == 200
    titles = [f["title"] for f in public.json()["snapshot_data"]["findings"]]
    assert "Missing shingles" in titles
