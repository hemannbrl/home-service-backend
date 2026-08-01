import pytest
from django.utils import timezone

from apps.billing.models import Plan, SubscriptionStatus, UsageRecord, WebhookEvent
from apps.billing.services.entitlements import (
    INSPECTIONS_METRIC,
    check_can_create_inspection,
    check_can_invite_member,
    get_limits,
    has_feature,
    record_inspection_created,
    reserve_inspection_slot,
)
from apps.billing.services.subscriptions import (
    process_webhook_event,
    record_webhook,
    set_plan,
)
from shared.exceptions import EntitlementError

pytestmark = pytest.mark.django_db


def test_trial_limits_apply_without_subscription(make_user, make_org):
    org = make_org(make_user())
    limits = get_limits(org)
    assert limits.max_users == 3
    assert limits.max_inspections_per_month == 50
    assert not has_feature(org, "ai_summaries")


def test_over_inspection_limit_raises(make_user, make_org):
    org = make_org(make_user())
    UsageRecord.objects.create(
        organization=org, metric=INSPECTIONS_METRIC,
        period=timezone.now().strftime("%Y-%m"), count=50,
    )
    with pytest.raises(EntitlementError):
        check_can_create_inspection(org)


def test_record_inspection_increments_usage(make_user, make_org):
    org = make_org(make_user())
    record_inspection_created(org)
    record_inspection_created(org)
    usage = UsageRecord.objects.get(organization=org, metric=INSPECTIONS_METRIC)
    assert usage.count == 2


def test_seat_limit_blocks_invite(make_user, make_org):
    from apps.organizations.models import Membership

    org = make_org(make_user())  # owner = 1 seat
    for i in range(2):  # fill to 3 total
        Membership.objects.create(
            organization=org, user=make_user(email=f"m{i}@example.com"),
            role=org.roles.get(slug="inspector"), status="active",
        )
    with pytest.raises(EntitlementError):
        check_can_invite_member(org)


def test_professional_plan_unlocks_features(make_user, make_org):
    org = make_org(make_user())
    set_plan(organization_id=org.id, plan_code="professional")
    assert has_feature(org, "ai_summaries")
    assert get_limits(org).max_users == 15


def test_webhook_is_idempotent(make_user, make_org):
    org = make_org(make_user())
    sub = set_plan(organization_id=org.id, plan_code="professional")
    sub.stripe_subscription_id = "sub_123"
    sub.save(update_fields=["stripe_subscription_id"])

    payload = {
        "id": "evt_1",
        "type": "customer.subscription.updated",
        "data": {"object": {"id": "sub_123", "status": "past_due"}},
    }
    event, created = record_webhook(stripe_event_id="evt_1", event_type=payload["type"], payload=payload)
    assert created
    process_webhook_event(event)

    sub.refresh_from_db()
    assert sub.status == SubscriptionStatus.PAST_DUE

    # Same event id again -> not created, still exactly one row.
    _event2, created2 = record_webhook(stripe_event_id="evt_1", event_type=payload["type"], payload=payload)
    assert not created2
    assert WebhookEvent.objects.filter(stripe_event_id="evt_1").count() == 1


def test_seeded_plans_exist():
    assert Plan.objects.filter(code="starter").exists()
    assert Plan.objects.filter(code="business").exists()


def test_reserve_slot_increments_and_enforces_limit(make_user, make_org):
    org = make_org(make_user())
    # Fill to one below the trial cap (50), then reserve the last slot.
    UsageRecord.objects.create(
        organization=org, metric=INSPECTIONS_METRIC,
        period=timezone.now().strftime("%Y-%m"), count=49,
    )
    reserve_inspection_slot(org)  # 49 -> 50, allowed
    usage = UsageRecord.objects.get(organization=org, metric=INSPECTIONS_METRIC)
    assert usage.count == 50
    with pytest.raises(EntitlementError):
        reserve_inspection_slot(org)  # at cap now
