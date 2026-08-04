from django.apps import AppConfig


class AIAssistanceConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.ai_assistance"
    label = "ai_assistance"

    def ready(self):
        # Import for the registration side effect so every AI action is
        # discoverable as soon as the app is loaded.
        from . import actions  # noqa: F401
