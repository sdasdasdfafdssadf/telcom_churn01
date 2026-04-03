from django.urls import path
from . import views

urlpatterns = [
    # 任务提交
    path('submit/', views.submit_task, name='submit_task'),
    
    # 任务列表
    path('list/', views.list_tasks, name='list_tasks'),
    
    # 任务统计
    path('statistics/', views.get_task_statistics, name='get_task_statistics'),
    
    # 单个任务操作
    path('<str:task_id>/', views.get_task, name='get_task'),
    path('<str:task_id>/cancel/', views.cancel_task, name='cancel_task'),
]