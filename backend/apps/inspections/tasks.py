"""Periodic inspection tasks."""
from celery import shared_task


@shared_task
def send_appointment_reminders(within_hours: int = 24) -> int:
    from .services.reminders import send_due_reminders

    return send_due_reminders(within_hours=within_hours)
