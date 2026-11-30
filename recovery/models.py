from django.conf import settings
from django.db import models


class RecoveryExportRecord(models.Model):
    """Tracks safe exports of accessible or backup-discovered media files."""

    STATUS_CHOICES = [
        ('exported', 'Exported'),
        ('failed', 'Failed'),
    ]

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='export_records',
    )
    media_file = models.ForeignKey(
        'scanner.ScannedMediaFile',
        on_delete=models.CASCADE,
        related_name='export_records',
    )
    export_destination = models.CharField(max_length=500)
    exported_filename = models.CharField(max_length=255)
    status = models.CharField(max_length=16, choices=STATUS_CHOICES, default='exported')
    notes = models.TextField(blank=True, default='')
    exported_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-exported_at']
        indexes = [
            models.Index(fields=['user', 'exported_at']),
        ]

    def __str__(self) -> str:
        return f"Export({self.exported_filename} - {self.status})"
