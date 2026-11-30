from django.contrib import admin
from .models import ConnectedDevice


@admin.register(ConnectedDevice)
class ConnectedDeviceAdmin(admin.ModelAdmin):
    list_display = ('model_name', 'user', 'connection_type', 'android_version', 'is_authorized', 'last_seen')
    list_filter = ('connection_type', 'is_authorized')
    search_fields = ('model_name', 'user__username')
