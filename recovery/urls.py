from django.urls import path
from . import views

app_name = 'recovery'

urlpatterns = [
    path('photos/', views.photos_view, name='photos'),
    path('videos/', views.videos_view, name='videos'),
    path('export/', views.export_selected_view, name='export_selected'),
]
