"""GROW-2: recurring service plan processing."""
from __future__ import annotations

from datetime import timedelta

from django.db import transaction
from django.utils import timezone

from .models import ServicePlan


@transaction.atomic
def process_due_plans() -> int:
    """For each active plan that's due, auto-create the next scheduled inspection
    (when a property + template are set) and advance next_visit_at."""
    from apps.inspections.services.create_inspection import (
        CreateInspectionCommand,
        create_inspection,
    )
    from apps.inspections.services.schedule import ScheduleCommand, schedule_inspection

    now = timezone.now()
    due = ServicePlan.objects.select_for_update().filter(active=True, next_visit_at__lte=now)
    n = 0
    for plan in due:
        visit_at = plan.next_visit_at
        if plan.property_id and plan.template_version_id:
            inspection = create_inspection(CreateInspectionCommand(
                organization_id=plan.organization_id,
                property_id=plan.property_id,
                customer_id=plan.customer_id,
                template_version_id=plan.template_version_id,
            ))
            schedule_inspection(ScheduleCommand(
                organization_id=plan.organization_id, inspection_id=inspection.id, scheduled_at=visit_at,
            ))
        plan.next_visit_at = visit_at + timedelta(days=ServicePlan.CADENCE_DAYS[plan.cadence])
        plan.save(update_fields=["next_visit_at", "updated_at"])
        n += 1
    return n
