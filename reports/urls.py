from django.urls import path
from . import views

app_name = 'reports'

urlpatterns = [
    path('', views.index_view, name='index'),
    path('history/', views.history_view, name='history'),
    path('create/', views.create_report_view, name='create'),
    path('download/<int:report_id>/', views.download_report_view, name='download'),
]
