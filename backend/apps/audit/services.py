"""Write audit events.

The only supported operation is append. Records are never updated or deleted by the
application (the admin is read-only), giving a trustworthy activity trail.
"""
from __future__ import annotations

from .models import AuditEvent


def record_audit(
    *,
    action: str,
    organization_id=None,
    actor_id=None,
    object_type: str = "",
    object_id: str = "",
    metadata: dict | None = None,
    request=None,
) -> AuditEvent:
    request_id = ""
    ip_address = None
    if request is not None:
        from shared.net import get_client_ip

        request_id = getattr(request, "request_id", "") or ""
        ip_address = get_client_ip(request)
        if actor_id is None and getattr(request, "user", None) and request.user.is_authenticated:
            actor_id = request.user.id

    return AuditEvent.objects.create(
        action=action,
        organization_id=organization_id,
        actor_id=actor_id,
        object_type=object_type,
        object_id=str(object_id) if object_id else "",
        metadata=metadata or {},
        request_id=request_id,
        ip_address=ip_address,
    )
