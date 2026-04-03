from django.urls import path
from . import views

urlpatterns = [
    path('upload/', views.upload_data, name='upload_data'),
    path('list/', views.list_data, name='list_data'),
    path('process/', views.process_data, name='process_data'),
    path('stats/', views.get_data_stats, name='get_data_stats'),
]