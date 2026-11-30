from django.urls import path
from . import views

app_name = 'devices'

urlpatterns = [
    path('', views.index_view, name='index'),
    path('import/', views.import_from_device_view, name='import_folder'),
]
