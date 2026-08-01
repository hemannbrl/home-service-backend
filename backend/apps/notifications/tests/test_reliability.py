"""EPIC-05 reliability tests (HSI-20, HSI-21)."""
import pytest

from apps.notifications.models import Notification, OutboxEvent, OutboxStatus
from apps.notifications.services.email import send_email
from apps.notifications.tasks import requeue_failed_outbox

pytestmark = pytest.mark.django_db


def test_send_email_is_idempotent_by_key(make_user, make_org, mailoutbox):
    org = make_org(make_user())
    key = "evt-1:customer@example.com"
    n1 = send_email(
        organization_id=org.id, recipient_email="customer@example.com",
        subject="Hi", body="Body", dedupe_key=key,
    )
    n2 = send_email(
        organization_id=org.id, recipient_email="customer@example.com",
        subject="Hi", body="Body", dedupe_key=key,
    )
    assert n1.id == n2.id                    # HSI-20: same notification
    assert len(mailoutbox) == 1              # sent only once
    assert Notification.objects.count() == 1


def test_requeue_failed_outbox_recovers(make_user, make_org):
    org = make_org(make_user())
    event = OutboxEvent.objects.create(
        event_type="something.unknown", organization=org, payload={},
        status=OutboxStatus.FAILED, attempts=3,
    )
    requeue_failed_outbox()  # flips to PENDING and re-enqueues (eager -> processed)
    event.refresh_from_db()
    # An unknown event is a no-op handler, so it processes cleanly to PROCESSED.
    assert event.status == OutboxStatus.PROCESSED
