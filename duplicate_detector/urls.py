from django.urls import path
from . import views

app_name = 'duplicate_detector'

urlpatterns = [
    path('', views.index_view, name='index'),
    path('rescan/', views.rescan_duplicates_view, name='rescan'),
    path('keep/<int:member_id>/', views.mark_keep_view, name='mark_keep'),
]
