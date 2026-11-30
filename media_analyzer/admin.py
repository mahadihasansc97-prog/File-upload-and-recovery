from django.contrib import admin
from .models import FileIntegrityResult, MediaMetadata


@admin.register(MediaMetadata)
class MediaMetadataAdmin(admin.ModelAdmin):
    list_display = ('media_file', 'width', 'height', 'duration_seconds', 'resolution_label', 'extracted_at')


@admin.register(FileIntegrityResult)
class FileIntegrityResultAdmin(admin.ModelAdmin):
    list_display = ('media_file', 'status', 'can_open_image', 'ffmpeg_checked', 'ffmpeg_readable', 'checked_at')
    list_filter = ('status', 'ffmpeg_checked')
