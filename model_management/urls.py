from django.urls import path
from . import views

urlpatterns = [
    # 模型版本管理
    path('models/', views.list_models, name='list_models'),
    path('models/create/', views.create_model, name='create_model'),
    path('models/<int:model_id>/', views.get_model_detail, name='get_model_detail'),
    path('models/<int:model_id>/update/', views.update_model, name='update_model'),
    path('models/<int:model_id>/delete/', views.delete_model, name='delete_model'),
    path('models/<int:model_id>/set-default/', views.set_default_model, name='set_default_model'),
    path('models/<int:model_id>/deprecate/', views.deprecate_model, name='deprecate_model'),
    
    # 模型部署管理
    path('deployments/', views.list_deployments, name='list_deployments'),
    
    # 统计和选项
    path('statistics/', views.get_model_statistics, name='get_model_statistics'),
    path('filter-options/', views.get_filter_options, name='get_filter_options'),
]