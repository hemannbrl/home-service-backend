from django.db import models

from shared.models import BaseModel


class ServicePlan(BaseModel):
    """GROW-2: a recurring maintenance agreement. A periodic sweep auto-creates the
    next scheduled inspection when a plan comes due and advances next_visit_at."""

    MONTHLY = "monthly"
    QUARTERLY = "quarterly"
    SEMIANNUAL = "semiannual"
    YEARLY = "yearly"
    CADENCES = [(MONTHLY, "Monthly"), (QUARTERLY, "Quarterly"), (SEMIANNUAL, "Every 6 months"), (YEARLY, "Yearly")]
    CADENCE_DAYS = {MONTHLY: 30, QUARTERLY: 91, SEMIANNUAL: 182, YEARLY: 365}

    organization = models.ForeignKey("organizations.Organization", on_delete=models.CASCADE, related_name="service_plans")
    customer = models.ForeignKey("customers.Customer", on_delete=models.CASCADE, related_name="service_plans")
    property = models.ForeignKey("properties.Property", on_delete=models.SET_NULL, null=True, blank=True, related_name="service_plans")
    template_version = models.ForeignKey("inspection_templates.TemplateVersion", on_delete=models.SET_NULL, null=True, blank=True)
    cadence = models.CharField(max_length=16, choices=CADENCES, default=MONTHLY)
    next_visit_at = models.DateTimeField()
    active = models.BooleanField(default=True)

    class Meta:
        ordering = ["next_visit_at"]
