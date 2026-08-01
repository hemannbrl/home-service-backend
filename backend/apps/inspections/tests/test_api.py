import pytest

pytestmark = pytest.mark.django_db


def test_api_create_and_fill_and_submit(api_client, inspection_setup, make_ready_asset):
    owner, org, prop, version = inspection_setup
    api_client.force_authenticate(owner)
    base = f"/api/v1/organizations/{org.id}/inspections"

    resp = api_client.post(
        f"{base}/",
        {"property": str(prop.id), "template_version": str(version.id)},
        format="json",
    )
    assert resp.status_code == 201, resp.content
    inspection_id = resp.json()["id"]

    for key, value in [("roof_ok", True), ("roof_photos", [make_ready_asset(org)])]:
        r = api_client.put(
            f"{base}/{inspection_id}/responses/",
            {"field_key": key, "value": value},
            format="json",
        )
        assert r.status_code == 200, r.content

    submit = api_client.post(f"{base}/{inspection_id}/submit/", format="json")
    assert submit.status_code == 200
    assert submit.json()["status"] == "submitted"


def test_api_submit_blocks_incomplete(api_client, inspection_setup):
    owner, org, prop, version = inspection_setup
    api_client.force_authenticate(owner)
    base = f"/api/v1/organizations/{org.id}/inspections"
    inspection_id = api_client.post(
        f"{base}/",
        {"property": str(prop.id), "template_version": str(version.id)},
        format="json",
    ).json()["id"]
    # Only answer one of two required fields.
    api_client.put(
        f"{base}/{inspection_id}/responses/",
        {"field_key": "roof_ok", "value": True},
        format="json",
    )
    resp = api_client.post(f"{base}/{inspection_id}/submit/", format="json")
    assert resp.status_code == 400


def test_inspection_isolation(api_client, inspection_setup, make_user, make_org):
    _owner, org, prop, version = inspection_setup
    from apps.inspections.services.create_inspection import (
        CreateInspectionCommand,
        create_inspection,
    )

    inspection = create_inspection(
        CreateInspectionCommand(
            organization_id=org.id, property_id=prop.id, template_version_id=version.id
        )
    )
    intruder = make_user(email="intruder@example.com")
    make_org(intruder, name="Other")
    api_client.force_authenticate(intruder)

    resp = api_client.get(
        f"/api/v1/organizations/{org.id}/inspections/{inspection.id}/"
    )
    assert resp.status_code == 404


def test_inspection_list_is_paginated(api_client, inspection_setup):
    owner, org, prop, version = inspection_setup
    from apps.inspections.services.create_inspection import (
        CreateInspectionCommand,
        create_inspection,
    )

    for _ in range(3):
        create_inspection(
            CreateInspectionCommand(
                organization_id=org.id, property_id=prop.id, template_version_id=version.id
            )
        )
    api_client.force_authenticate(owner)
    resp = api_client.get(f"/api/v1/organizations/{org.id}/inspections/?limit=2")
    body = resp.json()
    assert resp.status_code == 200
    assert body["count"] == 3            # HSI-16: paginated envelope
    assert len(body["results"]) == 2     # limit honored
