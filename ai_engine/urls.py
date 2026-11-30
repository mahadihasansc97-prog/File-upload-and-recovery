from django.urls import path
from . import views

app_name = 'ai_engine'

urlpatterns = [
    path('', views.index_view, name='index'),
    path('feasibility/', views.feasibility_view, name='feasibility'),
]
