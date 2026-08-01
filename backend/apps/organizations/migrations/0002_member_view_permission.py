"""HSI-10: backfill the new member.view permission into existing system roles."""
from django.db import migrations

_SLUGS = {"owner", "administrator", "manager", "office_staff"}


def add_member_view(apps, schema_editor):
    Role = apps.get_model("organizations", "Role")
    for role in Role.objects.filter(is_system=True, slug__in=_SLUGS):
        perms = set(role.permissions or [])
        if "member.view" not in perms:
            perms.add("member.view")
            role.permissions = sorted(perms)
            role.save(update_fields=["permissions"])


def remove_member_view(apps, schema_editor):
    Role = apps.get_model("organizations", "Role")
    for role in Role.objects.filter(is_system=True, slug__in=_SLUGS):
        perms = set(role.permissions or [])
        perms.discard("member.view")
        role.permissions = sorted(perms)
        role.save(update_fields=["permissions"])


class Migration(migrations.Migration):
    dependencies = [("organizations", "0001_initial")]
    operations = [migrations.RunPython(add_member_view, remove_member_view)]
