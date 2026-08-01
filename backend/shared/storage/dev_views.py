"""DEBUG-only endpoints that back the in-memory storage so local uploads work.

These are wired in config/urls.py only when DEBUG is true. In production, uploads
go directly to S3 via presigned URLs and these views don't exist.
"""
from __future__ import annotations

from django.http import Http404, HttpResponse
from django.views.decorators.csrf import csrf_exempt

from . import get_storage


@csrf_exempt
def dev_upload(request, storage_key):
    if request.method != "PUT":
        return HttpResponse(status=405)
    get_storage().write_bytes(
        storage_key=storage_key,
        data=request.body,
        content_type=request.META.get("CONTENT_TYPE", "application/octet-stream"),
    )
    return HttpResponse(status=200)


def dev_media(request, storage_key):
    storage = get_storage()
    if not storage.exists(storage_key):
        raise Http404
    data = storage.read_bytes(storage_key)
    if storage_key.endswith((".jpg", ".jpeg", ".thumb.jpg")):
        content_type = "image/jpeg"
    elif storage_key.endswith(".png"):
        content_type = "image/png"
    elif storage_key.endswith(".pdf"):
        content_type = "application/pdf"
    else:
        content_type = "application/octet-stream"
    return HttpResponse(data, content_type=content_type)
