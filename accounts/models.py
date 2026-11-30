from django.conf import settings
from django.db import models
from django.db.models.signals import post_save
from django.dispatch import receiver


class UserProfile(models.Model):
    """Per-user storage, scan, export, and privacy preferences."""

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='profile',
    )
    default_export_directory = models.CharField(
        max_length=255,
        blank=True,
        default='',
        help_text='Optional subfolder name inside your user export directory.',
    )
    auto_generate_thumbnails = models.BooleanField(default=True)
    enable_perceptual_hashing = models.BooleanField(default=True)
    allow_experimental_ai = models.BooleanField(default=False)
    anonymize_logs = models.BooleanField(default=True)
    scan_max_depth = models.PositiveSmallIntegerField(default=5)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self) -> str:
        return f"Profile({self.user.username})"


@receiver(post_save, sender=settings.AUTH_USER_MODEL)
def create_user_profile(sender, instance, created, **kwargs):
    if created:
        UserProfile.objects.create(user=instance)
