"""Outbox event handlers.

A handler turns a durable event into side effects (emails). The registry maps an
event type to its handler; unknown events are a no-op (logged), so adding a new
producer never breaks the drainer.

Handlers fan out via ``send_email_task`` with a per-recipient ``dedupe_key`` derived
from the outbox event id, so a re-processed event or retried task never emails the
same recipient twice (HSI-18/20).
"""
from __future__ import annotations

import logging

logger = logging.getLogger(__name__)

_HANDLERS: dict = {}


def handler(event_type: str):
    def _register(fn):
        _HANDLERS[event_type] = fn
        return fn

    return _register


def dispatch(event) -> None:
    fn = _HANDLERS.get(event.event_type)
    if fn is None:
        logger.info("No handler for outbox event %s", event.event_type)
        return
    fn(event.payload, event.organization_id, str(event.id))


def _queue_email(*, organization_id, recipient, subject, body, event_id):
    from .tasks import send_email_task

    send_email_task.delay(
        organization_id=str(organization_id) if organization_id else None,
        recipient_email=recipient,
        subject=subject,
        body=body,
        dedupe_key=f"{event_id}:{recipient}",
    )


def _maybe_sms(phone: str, body: str) -> None:
    """PAY-2: best-effort SMS alongside email. No-ops if Twilio isn't configured."""
    if not phone:
        return
    from .services.sms import send_sms

    try:
        send_sms(to=phone, body=body)
    except Exception:  # noqa: BLE001
        logger.exception("SMS dispatch failed")


def _portal_footer() -> str:
    """Invite appended to every homeowner-facing email so they can create/sign in
    to the portal and track all their inspections, reports and quotes in one place."""
    from django.conf import settings

    url = getattr(settings, "PORTAL_BASE_URL", "")
    if not url:
        return ""
    return (
        "\n—\n"
        "Track all your inspections, reports and quotes in one place. "
        f"Create or sign in to your homeowner account:\n{url}\n"
    )


@handler("marketing.email")
def _on_marketing_email(payload, organization_id, event_id):
    recipient = payload.get("recipient_email")
    subject = payload.get("subject", "")
    body = payload.get("body", "")
    if not recipient or not subject:
        return
    _queue_email(
        organization_id=organization_id,
        recipient=recipient,
        subject=subject,
        body=body + _portal_footer(),
        event_id=event_id,
    )


@handler("inspection.submitted")
def _on_submitted(payload, organization_id, event_id):
    from apps.inspections.models import Inspection

    inspection = Inspection.objects.filter(id=payload.get("inspection_id")).first()
    if inspection is None:
        return

    subject = f"Inspection {inspection.reference} submitted for review"
    body = (
        f"Inspection {inspection.reference} has been submitted and is ready "
        f"for your review."
    )
    for email in _reviewer_emails(organization_id):
        _queue_email(
            organization_id=organization_id, recipient=email,
            subject=subject, body=body, event_id=event_id,
        )


def _reviewer_emails(organization_id) -> list[str]:
    from apps.organizations.models import Membership

    return list(
        Membership.objects.filter(
            organization_id=organization_id,
            status="active",
            role__permissions__contains=["inspection.review"],
        )
        .values_list("user__email", flat=True)
        .distinct()
    )


@handler("member.invited")
def _on_member_invited(payload, organization_id, event_id):
    recipient = payload.get("recipient_email")
    accept_url = payload.get("accept_url")
    org_name = payload.get("organization_name", "an organization")
    if not recipient or not accept_url:
        return
    _queue_email(
        organization_id=organization_id,
        recipient=recipient,
        subject=f"You've been invited to {org_name}",
        body=(
            f"You've been invited to join {org_name} on the inspection platform.\n\n"
            f"Accept your invitation and set a password here:\n\n{accept_url}\n"
        ),
        event_id=event_id,
    )


@handler("auth.verify_email")
def _on_verify_email(payload, organization_id, event_id):
    recipient = payload.get("recipient_email")
    link = payload.get("link")
    if not recipient or not link:
        return
    _queue_email(
        organization_id=organization_id,
        recipient=recipient,
        subject="Verify your email",
        body=(
            "Welcome! Please confirm your email address to finish setting up your "
            f"account:\n\n{link}\n\nIf you didn't create an account, you can ignore this."
        ),
        event_id=event_id,
    )


@handler("auth.magic_link")
def _on_magic_link(payload, organization_id, event_id):
    recipient = payload.get("recipient_email")
    link = payload.get("link")
    if not recipient or not link:
        return
    _queue_email(
        organization_id=organization_id,
        recipient=recipient,
        subject="Your sign-in link",
        body=(
            "Here's your one-time sign-in link for your homeowner portal "
            f"(it expires in 30 minutes):\n\n{link}\n\n"
            "If you didn't request this, you can ignore this email."
        ),
        event_id=event_id,
    )


@handler("password.reset_requested")
def _on_password_reset(payload, organization_id, event_id):
    recipient = payload.get("recipient_email")
    link = payload.get("link")
    if not recipient or not link:
        return
    _queue_email(
        organization_id=organization_id,
        recipient=recipient,
        subject="Reset your password",
        body=(
            "We received a request to reset your password. Click the link below to "
            f"choose a new one (it expires in a few days):\n\n{link}\n\n"
            "If you didn't request this, you can safely ignore this email."
        ),
        event_id=event_id,
    )


@handler("review.requested")
def _on_review_requested(payload, organization_id, event_id):
    recipient = payload.get("recipient_email")
    link = payload.get("link")
    if not recipient or not link:
        return
    _queue_email(
        organization_id=organization_id,
        recipient=recipient,
        subject="How did we do?",
        body=(
            "Thanks for choosing us! We'd love your feedback — it only takes a "
            f"moment to leave a rating:\n\n{link}\n" + _portal_footer()
        ),
        event_id=event_id,
    )


@handler("agreement.requested")
def _on_agreement_requested(payload, organization_id, event_id):
    recipient = payload.get("recipient_email")
    link = payload.get("link")
    if not recipient or not link:
        return
    ref = payload.get("reference", "your inspection")
    _queue_email(
        organization_id=organization_id,
        recipient=recipient,
        subject="Please sign your inspection agreement",
        body=(
            f"Before {ref}, please review and sign your inspection service agreement:\n\n{link}\n"
            + _portal_footer()
        ),
        event_id=event_id,
    )


@handler("inspection.reminder")
def _on_inspection_reminder(payload, organization_id, event_id):
    from datetime import datetime

    recipient = payload.get("recipient_email")
    if not recipient:
        return
    try:
        when = datetime.fromisoformat(payload.get("scheduled_at", "")).strftime("%A, %B %-d at %-I:%M %p")
    except (ValueError, TypeError):
        when = payload.get("scheduled_at", "")
    addr = payload.get("property_address", "")
    _queue_email(
        organization_id=organization_id,
        recipient=recipient,
        subject="Reminder: your inspection is coming up",
        body=(
            f"This is a friendly reminder that your inspection{f' at {addr}' if addr else ''} is "
            f"scheduled for:\n\n{when}\n\nSee you then!" + _portal_footer()
        ),
        event_id=event_id,
    )
    _maybe_sms(payload.get("recipient_phone", ""), f"Reminder: your inspection is scheduled for {when}.")


@handler("inspection.scheduled")
def _on_inspection_scheduled(payload, organization_id, event_id):
    from datetime import datetime

    recipient = payload.get("recipient_email")
    if not recipient:
        return
    when_iso = payload.get("scheduled_at", "")
    try:
        when = datetime.fromisoformat(when_iso).strftime("%A, %B %-d at %-I:%M %p")
    except (ValueError, TypeError):
        when = when_iso
    verb = "rescheduled" if payload.get("rescheduled") else "scheduled"
    addr = payload.get("property_address", "")
    _queue_email(
        organization_id=organization_id,
        recipient=recipient,
        subject=f"Your inspection is {verb}",
        body=(
            f"Your inspection{f' at {addr}' if addr else ''} is {verb} for:\n\n{when}\n\n"
            "We'll send a reminder before your appointment."
            + _portal_footer()
        ),
        event_id=event_id,
    )


@handler("intake.requested")
def _on_intake_requested(payload, organization_id, event_id):
    recipient = payload.get("recipient_email")
    link = payload.get("link")
    if not recipient or not link:
        return
    note = payload.get("message") or ""
    _queue_email(
        organization_id=organization_id,
        recipient=recipient,
        subject="Please share your property details",
        body=(
            (f"{note}\n\n" if note else "")
            + f"Please fill in your details so we can schedule your inspection:\n\n{link}\n"
            + _portal_footer()
        ),
        event_id=event_id,
    )


@handler("quote.sent")
def _on_quote_sent(payload, organization_id, event_id):
    recipient = payload.get("recipient_email")
    url = payload.get("public_url")
    number = payload.get("number", "your quote")
    if not recipient or not url:
        return
    _queue_email(
        organization_id=organization_id,
        recipient=recipient,
        subject=f"Your quote {number}",
        body=f"Your quote is ready to review and approve:\n\n{url}\n" + _portal_footer(),
        event_id=event_id,
    )


@handler("report.shared")
def _on_report_shared(payload, organization_id, event_id):
    recipient = payload.get("recipient_email")
    url = payload.get("public_url")
    if not recipient or not url:
        return
    ref = payload.get("reference", "an inspection")
    _queue_email(
        organization_id=organization_id,
        recipient=recipient,
        subject=f"Inspection report shared with you ({ref})",
        body=(
            "An inspection report has been shared with you. You can review it and "
            f"build a repair request list here:\n\n{url}\n"
        ),
        event_id=event_id,
    )


@handler("report.message")
def _on_report_message(payload, organization_id, event_id):
    recipient = payload.get("recipient_email")
    url = payload.get("portal_url") or payload.get("public_url")
    message = payload.get("message", "")
    reference = payload.get("reference", "your inspection")
    if not recipient or not url:
        return
    _queue_email(
        organization_id=organization_id,
        recipient=recipient,
        subject=f"New reply about {reference}",
        body=(
            f"Your inspector replied:\n\n{message}\n\n"
            f"View the full conversation and reply in your portal:\n\n{url}\n"
        ),
        event_id=event_id,
    )


@handler("report.published")
def _on_report_published(payload, organization_id, event_id):
    recipient = payload.get("recipient_email")
    public_url = payload.get("public_url")
    if not recipient or not public_url:
        return
    _queue_email(
        organization_id=organization_id,
        recipient=recipient,
        subject="Your inspection report is ready",
        body=f"Your inspection report is available to view here:\n\n{public_url}\n" + _portal_footer(),
        event_id=event_id,
    )
