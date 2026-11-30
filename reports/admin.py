from django.contrib import admin
from .models import GeneratedReport


@admin.register(GeneratedReport)
class GeneratedReportAdmin(admin.ModelAdmin):
    list_display = ('title', 'user', 'total_files', 'valid_files', 'corrupted_files', 'exported_files', 'created_at')
    search_fields = ('title', 'user__username')
