from django.conf import settings
from django.db import models


class DuplicateGroup(models.Model):
    """Groups exact (SHA-256) or visually similar (pHash) media files for a user."""

    GROUP_TYPES = [
        ('exact_sha256', 'Exact Duplicate (SHA-256)'),
        ('perceptual_similar', 'Visually Similar (Perceptual Hash)'),
    ]

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='duplicate_groups',
    )
    group_type = models.CharField(max_length=24, choices=GROUP_TYPES, default='exact_sha256')
    hash_value = models.CharField(max_length=64, db_index=True)
    file_count = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-file_count', '-created_at']

    def __str__(self) -> str:
        return f"{self.get_group_type_display()} ({self.file_count} files)"


class DuplicateMember(models.Model):
    """Links a ScannedMediaFile to a DuplicateGroup with user-chosen keep flag."""

    group = models.ForeignKey(DuplicateGroup, on_delete=models.CASCADE, related_name='members')
    media_file = models.ForeignKey(
        'scanner.ScannedMediaFile',
        on_delete=models.CASCADE,
        related_name='duplicate_memberships',
    )
    is_marked_keep = models.BooleanField(default=False)

    class Meta:
        unique_together = ('group', 'media_file')

    def __str__(self) -> str:
        return f"{self.media_file.original_filename} (keep={self.is_marked_keep})"
