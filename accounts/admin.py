from django.contrib import admin
from .models import UserProfile


@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    list_display = (
        'user',
        'auto_generate_thumbnails',
        'enable_perceptual_hashing',
        'allow_experimental_ai',
        'created_at',
    )
    search_fields = ('user__username', 'user__email')
