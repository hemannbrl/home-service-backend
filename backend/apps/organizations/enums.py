from django.db import models


class TradeType(models.TextChoices):
    ROOFING = "roofing", "Roofing"
    HVAC = "hvac", "HVAC"
    PLUMBING = "plumbing", "Plumbing"
    ELECTRICAL = "electrical", "Electrical"
    PEST_CONTROL = "pest_control", "Pest Control"
    POOL_SERVICE = "pool_service", "Pool Service"
    CHIMNEY = "chimney", "Chimney"
    RESTORATION = "restoration", "Restoration"
    FOUNDATION = "foundation", "Foundation Repair"
    SOLAR = "solar", "Solar"
    HOME_INSPECTION = "home_inspection", "Home Inspection"
    OTHER = "other", "Other"


class SubscriptionStatus(models.TextChoices):
    TRIALING = "trialing", "Trialing"
    ACTIVE = "active", "Active"
    PAST_DUE = "past_due", "Past Due"
    CANCELED = "canceled", "Canceled"


class MembershipStatus(models.TextChoices):
    INVITED = "invited", "Invited"
    ACTIVE = "active", "Active"
    SUSPENDED = "suspended", "Suspended"
