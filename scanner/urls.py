from django.urls import path
from . import views

app_name = 'scanner'

urlpatterns = [
    path('', views.index_view, name='index'),
    path('upload/', views.upload_scan_view, name='upload_scan'),
    path('folder/', views.folder_scan_view, name='folder_scan'),
    path('backup/', views.backup_scan_view, name='backup_scan'),
    path('cancel/<int:scan_id>/', views.cancel_scan_view, name='cancel_scan'),
    path('api/progress/<int:scan_id>/', views.scan_progress_api, name='progress_api'),
]
