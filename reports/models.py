import uuid
from django.conf import settings
from django.db import models


def user_report_path(instance, filename: str) -> str:
    return f"reports/user_{instance.user_id}/{uuid.uuid4().hex}.pdf"


class GeneratedReport(models.Model):
    """Stores metadata and file path for downloadable PDF audit reports."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='generated_reports',
    )
    scan_session = models.ForeignKey(
        'scanner.ScanSession',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='reports',
    )
    title = models.CharField(max_length=255)
    pdf_file = models.FileField(upload_to=user_report_path)
    total_files = models.PositiveIntegerField(default=0)
    valid_files = models.PositiveIntegerField(default=0)
    corrupted_files = models.PositiveIntegerField(default=0)
    exported_files = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self) -> str:
        return f"Report({self.title})"
