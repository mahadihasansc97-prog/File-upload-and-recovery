import uuid
from pathlib import Path
from django.conf import settings
from django.db import models


def user_upload_path(instance, filename: str) -> str:
    """Generate a safe server-side filename isolated per user."""
    ext = Path(filename).suffix.lower()[:10]
    return f"uploads/user_{instance.user_id}/{uuid.uuid4().hex}{ext}"


def user_thumb_path(instance, filename: str) -> str:
    return f"thumbnails/user_{instance.user_id}/{uuid.uuid4().hex}.jpg"


class ScanSession(models.Model):
    """Tracks a media discovery/analysis scan session."""

    SOURCE_CHOICES = [
        ('upload', 'Manual File Upload'),
        ('local_folder', 'Accessible Folder'),
        ('sdcard', 'SD / Memory Card'),
        ('adb', 'Android USB (ADB)'),
        ('backup', 'Backup Archive (.zip)'),
    ]

    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('running', 'Running'),
        ('completed', 'Completed'),
        ('cancelled', 'Cancelled'),
        ('failed', 'Failed'),
    ]

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='scan_sessions',
    )
    device = models.ForeignKey(
        'devices.ConnectedDevice',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='scan_sessions',
    )
    source_type = models.CharField(max_length=20, choices=SOURCE_CHOICES, default='upload')
    source_label = models.CharField(max_length=255, default='Manual Upload')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending', db_index=True)
    total_files = models.PositiveIntegerField(default=0)
    processed_files = models.PositiveIntegerField(default=0)
    photos_found = models.PositiveIntegerField(default=0)
    videos_found = models.PositiveIntegerField(default=0)
    valid_files = models.PositiveIntegerField(default=0)
    corrupted_files = models.PositiveIntegerField(default=0)
    duplicate_files = models.PositiveIntegerField(default=0)
    error_message = models.TextField(blank=True, default='')
    started_at = models.DateTimeField(auto_now_add=True)
    completed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['-started_at']
        indexes = [
            models.Index(fields=['user', 'started_at']),
            models.Index(fields=['user', 'status']),
        ]

    @property
    def progress_percent(self) -> int:
        if self.total_files <= 0:
            return 100 if self.status == 'completed' else 0
        return min(100, int((self.processed_files / self.total_files) * 100))

    def __str__(self) -> str:
        return f"Scan #{self.id} ({self.get_source_type_display()} - {self.status})"


class ScannedMediaFile(models.Model):
    """Represents a discovered or uploaded photo/video file."""

    MEDIA_TYPES = [
        ('image', 'Photo'),
        ('video', 'Video'),
        ('unknown', 'Unknown'),
    ]

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='media_files',
    )
    scan_session = models.ForeignKey(
        ScanSession,
        on_delete=models.CASCADE,
        related_name='media_files',
    )
    original_filename = models.CharField(max_length=255)
    stored_file = models.FileField(upload_to=user_upload_path, max_length=500)
    thumbnail = models.ImageField(upload_to=user_thumb_path, null=True, blank=True, max_length=500)
    source_path = models.CharField(max_length=500, blank=True, default='')
    media_type = models.CharField(max_length=16, choices=MEDIA_TYPES, default='unknown', db_index=True)
    file_extension = models.CharField(max_length=16, blank=True, default='')
    detected_format = models.CharField(max_length=32, blank=True, default='UNKNOWN')
    file_size = models.BigIntegerField(default=0)
    sha256_hash = models.CharField(max_length=64, blank=True, default='', db_index=True)
    perceptual_hash = models.CharField(max_length=64, blank=True, default='', db_index=True)
    is_accessible = models.BooleanField(default=True)
    is_backup_copy = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['user', 'media_type']),
            models.Index(fields=['user', 'sha256_hash']),
        ]

    def __str__(self) -> str:
        return f"{self.original_filename} ({self.detected_format})"
