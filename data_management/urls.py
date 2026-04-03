from django.urls import path
from . import views

urlpatterns = [
    path('upload/', views.upload_data, name='upload_data'),
    path('list/', views.list_data, name='list_data'),
    path('process/', views.process_data, name='process_data'),
    path('stats/', views.get_data_stats, name='get_data_stats'),
    path('delete/', views.delete_data, name='delete_data'),
    path('content/', views.get_data_content, name='get_data_content'),
    path('dashboard/', views.get_dashboard_data, name='get_dashboard_data'),
    path('dashboard/clear-cache/', views.clear_dashboard_cache, name='clear_dashboard_cache'),
    path('validate/', views.validate_data_quality, name='validate_data_quality'),
    path('quality-report/', views.get_data_quality_report, name='get_data_quality_report'),
]