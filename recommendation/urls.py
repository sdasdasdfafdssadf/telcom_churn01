from django.urls import path
from . import views

urlpatterns = [
    path('generate/', views.generate_recommendation, name='generate_recommendation'),
    path('list/', views.list_recommendations, name='list_recommendations'),
    path('execute/', views.execute_intervention, name='execute_intervention'),
    path('track/', views.track_intervention, name='track_intervention'),
    path('evaluate/', views.evaluate_recommendation, name='evaluate_recommendation'),
    path('intelligent/', views.recommend_interventions, name='recommend_interventions'),
]