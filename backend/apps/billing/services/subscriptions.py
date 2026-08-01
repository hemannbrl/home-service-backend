"""Subscription management and Stripe webhook processing."""
from __future__ import annotations

from uuid import UUID

from django.db import transaction

from shared.exceptions import NotFound, ValidationError

from ..models import Plan, Subscription, SubscriptionStatus, WebhookEvent


@transaction.atomic
def set_plan(*, organization_id: UUID, plan_code: str) -> Subscription:
    """Assign a plan to an organization (used after successful checkout)."""
    plan = Plan.objects.filter(code=plan_code, is_active=True).first()
    if plan is None:
        raise ValidationError("Unknown plan.")

    subscription, _ = Subscription.objects.update_or_create(
        organization_id=organization_id,
        defaults={"plan": plan, "status": SubscriptionStatus.ACTIVE},
    )
    return subscription


def record_webhook(*, stripe_event_id: str, event_type: str, payload: dict) -> tuple[WebhookEvent, bool]:
    """Idempotently record an inbound webhook. Returns (event, created)."""
    event, created = WebhookEvent.objects.get_or_create(
        stripe_event_id=stripe_event_id,
        defaults={"event_type": event_type, "payload": payload},
    )
    return event, created


_STATUS_MAP = {
    "active": SubscriptionStatus.ACTIVE,
    "trialing": SubscriptionStatus.TRIALING,
    "past_due": SubscriptionStatus.PAST_DUE,
    "canceled": SubscriptionStatus.CANCELED,
    "unpaid": SubscriptionStatus.PAST_DUE,
}


@transaction.atomic
def apply_subscription_event(*, stripe_subscription_id: str, stripe_status: str) -> Subscription:
    """Update local subscription state from a Stripe subscription object."""
    subscription = Subscription.objects.filter(
        stripe_subscription_id=stripe_subscription_id
    ).first()
    if subscription is None:
        raise NotFound("No local subscription for this Stripe id.")
    subscription.status = _STATUS_MAP.get(stripe_status, subscription.status)
    subscription.save(update_fields=["status", "updated_at"])
    return subscription


def process_webhook_event(event: WebhookEvent) -> None:
    """Dispatch a recorded webhook by type. Idempotent via the processed flag."""
    if event.processed:
        return

    data_object = (event.payload.get("data") or {}).get("object") or {}
    if event.event_type == "checkout.session.completed":
        # PAY-1: mark the matching job invoice paid.
        from apps.invoicing.services import mark_paid_by_session

        session_id = data_object.get("id")
        if session_id:
            mark_paid_by_session(session_id)
    if event.event_type in ("customer.subscription.updated", "customer.subscription.deleted"):
        sub_id = data_object.get("id")
        status = data_object.get("status", "")
        if sub_id:
            try:
                apply_subscription_event(stripe_subscription_id=sub_id, stripe_status=status)
            except NotFound:
                pass

    event.processed = True
    event.save(update_fields=["processed", "updated_at"])
