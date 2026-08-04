from django.conf import settings
from django.db import models

from shared.models import BaseModel


class ReportStatus(models.TextChoices):
    GENERATING = "generating", "Generating"
    READY = "ready", "Ready"
    FAILED = "failed", "Failed"
    PUBLISHED = "published", "Published"


class Report(BaseModel):
    """A generated report for an inspection.

    A report is immutable after publication — the html snapshot and pdf are frozen.
    Corrections create a new version rather than mutating a published one.
    """

    organization = models.ForeignKey(
        "organizations.Organization", on_delete=models.PROTECT, related_name="reports"
    )
    inspection = models.ForeignKey(
        "inspections.Inspection", on_delete=models.CASCADE, related_name="reports"
    )
    version = models.PositiveIntegerField()
    status = models.CharField(
        max_length=16, choices=ReportStatus.choices, default=ReportStatus.GENERATING
    )
    html_snapshot = models.TextField(blank=True)
    snapshot_data = models.JSONField(default=dict, blank=True)
    pdf_storage_key = models.CharField(max_length=512, blank=True)
    generation_error = models.CharField(max_length=500, blank=True)
    # FLOW-4: publish + email the homeowner + create a quote as soon as the PDF is ready.
    auto_send = models.BooleanField(default=False)

    # Public access: only the hash of the token is stored.
    public_token_hash = models.CharField(max_length=64, blank=True, db_index=True)
    public_expires_at = models.DateTimeField(null=True, blank=True)
    public_revoked = models.BooleanField(default=False)

    generated_at = models.DateTimeField(null=True, blank=True)
    published_at = models.DateTimeField(null=True, blank=True)

    # The inspector must review the rendered report before it can be sent to the
    # client; this records that review (a small quality/liability trail).
    reviewed_at = models.DateTimeField(null=True, blank=True)
    reviewed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
        related_name="reviewed_reports",
    )

    class Meta:
        ordering = ["-version"]
        constraints = [
            models.UniqueConstraint(
                fields=["inspection", "version"], name="uniq_report_version_per_inspection"
            )
        ]

    def __str__(self):
        return f"Report v{self.version} for {self.inspection_id}"

    @property
    def is_published(self) -> bool:
        return self.status == ReportStatus.PUBLISHED


class ReportComment(BaseModel):
    """A message in the report conversation between the client and the inspector.

    ``author_role`` distinguishes who sent it so both the portal and the inspector
    app can render the thread as a two-way chat.
    """

    CLIENT = "client"
    INSPECTOR = "inspector"

    report = models.ForeignKey(Report, on_delete=models.CASCADE, related_name="comments")
    author_name = models.CharField(max_length=255, blank=True)
    body = models.TextField()
    author_role = models.CharField(max_length=16, default=CLIENT)

    class Meta:
        ordering = ["created_at"]


class ReportShare(BaseModel):
    """INSP-2: a report shared with a real-estate agent (or other party). Each
    share has its OWN public token, so it resolves to the same report without
    touching the homeowner's original link."""

    report = models.ForeignKey(Report, on_delete=models.CASCADE, related_name="shares")
    name = models.CharField(max_length=255, blank=True)
    email = models.EmailField()
    role = models.CharField(max_length=32, default="agent")
    token_hash = models.CharField(max_length=64, blank=True, db_index=True)

    class Meta:
        ordering = ["-created_at"]


class RepairRequestItem(BaseModel):
    """INSP-1: a line on the buyer/agent 'repair request list' built from report
    findings — the category-defining home-inspection collaboration feature. Each
    item is self-contained (title/severity copied) so it survives report edits,
    and records who added it for the audit trail."""

    REPAIR = "repair"
    REPLACE = "replace"
    CREDIT = "credit"
    INFO = "info"
    ACTIONS = [(REPAIR, "Repair"), (REPLACE, "Replace"), (CREDIT, "Credit"), (INFO, "More info")]

    report = models.ForeignKey(Report, on_delete=models.CASCADE, related_name="repair_items")
    finding_id = models.CharField(max_length=64, blank=True)  # id within the report snapshot
    title = models.CharField(max_length=500)
    severity = models.CharField(max_length=32, blank=True)
    action = models.CharField(max_length=16, choices=ACTIONS, default=REPAIR)
    note = models.TextField(blank=True)
    author_name = models.CharField(max_length=255, blank=True)

    class Meta:
        ordering = ["created_at"]


class ReportAccessLog(BaseModel):
    """Append-only log of public report views and actions."""

    report = models.ForeignKey(Report, on_delete=models.CASCADE, related_name="access_logs")
    action = models.CharField(max_length=32)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    user_agent = models.CharField(max_length=300, blank=True)

    class Meta:
        ordering = ["-created_at"]
