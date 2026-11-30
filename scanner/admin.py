from django.contrib import admin
from .models import ScanSession, ScannedMediaFile


@admin.register(ScanSession)
class ScanSessionAdmin(admin.ModelAdmin):
    list_display = ('id', 'user', 'source_type', 'status', 'total_files', 'valid_files', 'corrupted_files', 'started_at')
    list_filter = ('source_type', 'status')
    search_fields = ('user__username', 'source_label')


@admin.register(ScannedMediaFile)
class ScannedMediaFileAdmin(admin.ModelAdmin):
    list_display = ('original_filename', 'user', 'media_type', 'detected_format', 'file_size', 'created_at')
    list_filter = ('media_type', 'detected_format', 'is_backup_copy')
    search_fields = ('original_filename', 'sha256_hash', 'user__username')
