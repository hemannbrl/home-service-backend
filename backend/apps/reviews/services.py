"""GROW-1: request + submit reviews."""
from __future__ import annotations

from uuid import UUID

from django.conf import settings
from django.db import transaction
from django.db.models import Avg, Count
from django.utils import timezone

from shared.events import record_event
from shared.exceptions import NotFound, ValidationError
from shared.tokens import generate_token, hash_token

from .models import Review


@transaction.atomic
def request_review(*, organization_id: UUID, inspection_id: UUID) -> tuple[Review, str]:
    from apps.inspections.models import Inspection

    inspection = (
        Inspection.objects.select_related("customer")
        .filter(id=inspection_id, organization_id=organization_id)
        .first()
    )
    if inspection is None:
        raise NotFound("Inspection not found.")
    token = generate_token()
    review, _ = Review.objects.update_or_create(
        inspection=inspection, submitted_at__isnull=True,
        defaults={"organization_id": organization_id, "customer": inspection.customer,
                  "token_hash": hash_token(token)},
    )
    email = getattr(inspection.customer, "email", "")
    if email:
        record_event(
            event_type="review.requested",
            payload={"recipient_email": email, "link": f"{settings.PUBLIC_APP_URL}/review/{token}"},
            organization_id=organization_id,
        )
    return review, token


def resolve_review(token: str) -> Review:
    review = Review.objects.select_related("organization").filter(token_hash=hash_token(token)).first()
    if review is None:
        raise NotFound("Review not found.")
    return review


@transaction.atomic
def submit_review(*, token: str, rating: int, body: str, author_name: str) -> Review:
    review = Review.objects.select_for_update().filter(token_hash=hash_token(token)).first()
    if review is None:
        raise NotFound("Review not found.")
    if not (1 <= int(rating) <= 5):
        raise ValidationError("Rating must be between 1 and 5.")
    review.rating = int(rating)
    review.body = (body or "").strip()
    review.author_name = (author_name or "").strip()[:255]
    review.submitted_at = timezone.now()
    review.save(update_fields=["rating", "body", "author_name", "submitted_at", "updated_at"])
    return review


def review_summary(organization) -> dict:
    agg = Review.objects.filter(organization=organization, submitted_at__isnull=False).aggregate(
        avg=Avg("rating"), n=Count("id")
    )
    return {"average": round(agg["avg"], 1) if agg["avg"] else None, "count": agg["n"]}
