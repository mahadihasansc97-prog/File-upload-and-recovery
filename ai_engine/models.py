from django.conf import settings
from django.db import models


class AnalysisResult(models.Model):
    """Rule-based and OpenCV quality/category estimate for a media file."""

    media_file = models.OneToOneField(
        'scanner.ScannedMediaFile',
        on_delete=models.CASCADE,
        related_name='ai_analysis',
    )
    quality_score = models.FloatField(default=0.0, help_text='Estimated quality score (0-100), not a guarantee.')
    visual_category = models.CharField(max_length=64, default='general_media')
    confidence_score = models.FloatField(default=0.0, help_text='Estimate confidence (0.0-1.0).')
    confidence_explanation = models.TextField(blank=True, default='')
    is_experimental = models.BooleanField(default=True)
    analyzed_at = models.DateTimeField(auto_now=True)

    def __str__(self) -> str:
        return f"AI({self.media_file.original_filename}: {self.visual_category})"


class FeasibilityAssessment(models.Model):
    """Honest recovery feasibility evaluation based on storage and file conditions."""

    CATEGORY_CHOICES = [
        ('accessible_file', 'Accessible file'),
        ('backup_available', 'Backup copy available'),
        ('damaged_partial', 'Damaged but partially readable'),
        ('not_confirmed', 'Recovery not confirmed'),
        ('unlikely_unsupported', 'Recovery unlikely or unsupported'),
    ]

    STORAGE_CHOICES = [
        ('android_internal', 'Android Internal Storage'),
        ('android_media_folder', 'Android Accessible Media Folder'),
        ('sd_card', 'SD / Memory Card'),
        ('backup_archive', 'Backup Archive / Cloud Export'),
        ('local_disk', 'Local Computer Folder'),
    ]

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='feasibility_assessments',
    )
    media_file = models.ForeignKey(
        'scanner.ScannedMediaFile',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='feasibility_assessments',
    )
    storage_source = models.CharField(max_length=32, choices=STORAGE_CHOICES, default='android_internal')
    android_version = models.CharField(max_length=32, blank=True, default='')
    has_backup = models.BooleanField(default=False)
    is_accessible = models.BooleanField(default=False)
    is_sdcard = models.BooleanField(default=False)
    is_damaged = models.BooleanField(default=False)
    category = models.CharField(max_length=32, choices=CATEGORY_CHOICES, default='not_confirmed')
    explanation = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self) -> str:
        return f"Feasibility({self.get_category_display()})"
