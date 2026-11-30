from django.contrib import admin
from .models import RecoveryExportRecord


@admin.register(RecoveryExportRecord)
class RecoveryExportRecordAdmin(admin.ModelAdmin):
    list_display = ('exported_filename', 'user', 'status', 'export_destination', 'exported_at')
    list_filter = ('status',)
    search_fields = ('exported_filename', 'user__username')
