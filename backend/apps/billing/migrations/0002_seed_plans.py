from django.db import migrations


def seed_plans(apps, schema_editor):
    Plan = apps.get_model("billing", "Plan")
    from apps.billing.plans import PLAN_DEFINITIONS

    for definition in PLAN_DEFINITIONS:
        Plan.objects.update_or_create(
            code=definition["code"],
            defaults={
                "name": definition["name"],
                "price": definition["price"],
                "max_users": definition["max_users"],
                "max_inspections_per_month": definition["max_inspections_per_month"],
                "features": definition["features"],
            },
        )


def unseed(apps, schema_editor):
    Plan = apps.get_model("billing", "Plan")
    Plan.objects.filter(code__in=["starter", "professional", "business"]).delete()


class Migration(migrations.Migration):
    dependencies = [("billing", "0001_initial")]
    operations = [migrations.RunPython(seed_plans, unseed)]
