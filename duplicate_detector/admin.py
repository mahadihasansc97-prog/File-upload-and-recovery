from django.contrib import admin
from .models import DuplicateGroup, DuplicateMember


@admin.register(DuplicateGroup)
class DuplicateGroupAdmin(admin.ModelAdmin):
    list_display = ('id', 'user', 'group_type', 'file_count', 'created_at')
    list_filter = ('group_type',)


@admin.register(DuplicateMember)
class DuplicateMemberAdmin(admin.ModelAdmin):
    list_display = ('group', 'media_file', 'is_marked_keep')
    list_filter = ('is_marked_keep',)
