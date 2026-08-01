"""Build an immutable data snapshot and HTML for a report.

The snapshot captures everything the report shows at generation time so the report
never changes if the underlying inspection is later edited (a corrected report is a
new version). Media is referenced by signed URLs resolved at render time.
"""
from __future__ import annotations

from django.template.loader import render_to_string

from apps.media.models import MediaAsset, ProcessingStatus


def build_snapshot(inspection) -> dict:
    org = inspection.organization
    findings = [
        {
            "id": str(f.id),
            "title": f.title,
            "category": f.category,
            "description": f.description,
            "severity": f.severity,
            "recommended_action": f.recommended_action,
            "estimated_urgency": f.estimated_urgency,
        }
        for f in inspection.findings.all()
    ]

    photos = []
    for asset in MediaAsset.objects.filter(
        organization=org, inspection=inspection, processing_status=ProcessingStatus.READY,
        media_type="image",
    ):
        photos.append({"id": str(asset.id), "filename": asset.original_filename,
                       "storage_key": asset.storage_key, "thumbnail_key": asset.thumbnail_key})

    return {
        "organization": {
            "name": org.name,
            "branding": org.branding_settings,
        },
        "inspection": {
            "reference": inspection.reference,
            "completed_at": inspection.completed_at.isoformat() if inspection.completed_at else None,
        },
        "customer": {"name": inspection.customer.name},
        "property": {"address": inspection.property.full_address},
        "findings": findings,
        "photos": photos,
    }


def render_html(snapshot: dict) -> str:
    # HSI-33: sign thumbnail URLs at render time so the PDF embeds the photos. The
    # renderer fetches them immediately, well within the URL TTL.
    from shared.storage import get_storage

    storage = get_storage()
    render_ctx = {**snapshot}
    photos = []
    for p in snapshot.get("photos", []):
        key = p.get("thumbnail_key") or p.get("storage_key")
        url = storage.generate_download_url(storage_key=key, expires_in=900) if key else None
        photos.append({**p, "url": url})
    render_ctx["photos"] = photos
    return render_to_string("reports/report.html", {"s": render_ctx})
