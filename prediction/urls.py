from django.urls import path
from . import views

urlpatterns = [
    path('batch/', views.batch_predict, name='batch_predict'),
    path('single/', views.single_predict, name='single_predict'),
    path('explain/', views.explain_prediction, name='explain_prediction'),
    path('simulate/', views.simulate_scenario, name='simulate_scenario'),
    path('spark/status/', views.spark_status, name='spark_status'),
    path('comparison/', views.model_comparison, name='model_comparison'),
    path('train/', views.train_model, name='train_model'),
    path('training_status/', views.get_training_status, name='get_training_status'),
    path('batch_status/', views.get_batch_prediction_status, name='get_batch_prediction_status'),
    path('status/', views.get_model_status, name='get_model_status'),
]
