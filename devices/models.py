from django.conf import settings
from django.db import models


class ConnectedDevice(models.Model):
    """Represents an authorized Android USB device or removable storage source."""

    CONNECTION_CHOICES = [
        ('adb_usb', 'Android USB (ADB)'),
        ('sd_card', 'SD / Memory Card'),
        ('manual', 'Manual Upload / Folder'),
    ]

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='connected_devices',
    )
    serial_masked = models.CharField(max_length=64, blank=True, default='')
    model_name = models.CharField(max_length=120, blank=True, default='Unknown Device')
    android_version = models.CharField(max_length=40, blank=True, default='')
    connection_type = models.CharField(max_length=20, choices=CONNECTION_CHOICES, default='adb_usb')
    is_authorized = models.BooleanField(default=False)
    accessible_folders = models.JSONField(default=list, blank=True)
    last_seen = models.DateTimeField(auto_now=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-last_seen']
        indexes = [
            models.Index(fields=['user', 'last_seen']),
        ]

    def __str__(self) -> str:
        return f"{self.model_name} ({self.get_connection_type_display()})"
