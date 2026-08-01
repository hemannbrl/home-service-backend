from celery import shared_task


@shared_task
def process_service_plans() -> int:
    from .services import process_due_plans

    return process_due_plans()
