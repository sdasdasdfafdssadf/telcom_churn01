from django.urls import path
from . import views

urlpatterns = [
    # 审计日志列表
    path('list/', views.list_logs, name='list_logs'),
    
    # 审计日志详情
    path('<int:log_id>/', views.get_log_detail, name='get_log_detail'),
    
    # 审计日志统计
    path('statistics/', views.get_log_statistics, name='get_log_statistics'),
    
    # 过滤选项
    path('filter-options/', views.get_filter_options, name='get_filter_options'),
    
    # 导出日志
    path('export/', views.export_logs, name='export_logs'),
]