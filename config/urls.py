"""
URL configuration for DeepRecover AI.
"""

from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path
from dashboard.views import landing_view

urlpatterns = [
    path('', landing_view, name='landing'),
    path('admin/', admin.site.urls),
    path('accounts/', include('accounts.urls')),
    path('dashboard/', include('dashboard.urls')),
    path('devices/', include('devices.urls')),
    path('scanner/', include('scanner.urls')),
    path('recovery/', include('recovery.urls')),
    path('analyzer/', include('media_analyzer.urls')),
    path('ai/', include('ai_engine.urls')),
    path('duplicates/', include('duplicate_detector.urls')),
    path('reports/', include('reports.urls')),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
