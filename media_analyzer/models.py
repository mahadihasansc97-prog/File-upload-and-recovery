from django.db import models


class MediaMetadata(models.Model):
    """Extracted metadata for a scanned photo or video."""

    media_file = models.OneToOneField(
        'scanner.ScannedMediaFile',
        on_delete=models.CASCADE,
        related_name='metadata',
    )
    width = models.PositiveIntegerField(null=True, blank=True)
    height = models.PositiveIntegerField(null=True, blank=True)
    duration_seconds = models.FloatField(null=True, blank=True)
    video_codec = models.CharField(max_length=64, blank=True, default='')
    audio_codec = models.CharField(max_length=64, blank=True, default='')
    resolution_label = models.CharField(max_length=32, blank=True, default='')
    exif_data = models.JSONField(default=dict, blank=True)
    file_created_at = models.DateTimeField(null=True, blank=True)
    file_modified_at = models.DateTimeField(null=True, blank=True)
    extracted_at = models.DateTimeField(auto_now=True)

    def __str__(self) -> str:
        return f"Metadata({self.media_file.original_filename})"


class FileIntegrityResult(models.Model):
    """Integrity verification result without modifying the original media file."""

    STATUS_CHOICES = [
        ('valid', 'Valid'),
        ('partially_readable', 'Partially Readable'),
        ('corrupted', 'Corrupted / Damaged'),
        ('unsupported', 'Unsupported Format'),
    ]

    media_file = models.OneToOneField(
        'scanner.ScannedMediaFile',
        on_delete=models.CASCADE,
        related_name='integrity',
    )
    status = models.CharField(max_length=24, choices=STATUS_CHOICES, default='unsupported', db_index=True)
    can_open_image = models.BooleanField(default=False)
    ffmpeg_checked = models.BooleanField(default=False)
    ffmpeg_readable = models.BooleanField(default=False)
    details = models.TextField(blank=True, default='')
    checked_at = models.DateTimeField(auto_now=True)

    def __str__(self) -> str:
        return f"Integrity({self.media_file.original_filename}: {self.status})"
