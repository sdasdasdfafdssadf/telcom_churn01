from django.urls import path
from . import views

urlpatterns = [
    path('batch/', views.batch_predict, name='batch_predict'),
    path('single/', views.single_predict, name='single_predict'),
    path('explain/', views.explain_prediction, name='explain_prediction'),
    path('simulate/', views.simulate_scenario, name='simulate_scenario'),
    path('recommend/', views.recommend_interventions, name='recommend_interventions'),
    path('spark/status/', views.spark_status, name='spark_status'),
    path('comparison/', views.model_comparison, name='model_comparison'),
]
