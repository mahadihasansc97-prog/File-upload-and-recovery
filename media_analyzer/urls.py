from django.urls import path
from . import views

app_name = 'media_analyzer'

urlpatterns = [
    path('integrity/', views.integrity_view, name='integrity'),
    path('metadata/', views.metadata_view, name='metadata'),
    path('recheck/<int:file_id>/', views.recheck_file_view, name='recheck'),
]
