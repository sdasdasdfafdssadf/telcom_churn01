from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
import json
from .recommendation_engine import RecommendationEngine

@csrf_exempt
def generate_recommendation(request):
    """生成推荐API"""
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            customer_data = data.get('customer_data', {})
            top_factors = data.get('top_factors', None)
            
            # 转换top_factors为DataFrame
            if top_factors is not None:
                import pandas as pd
                top_factors = pd.DataFrame(top_factors)
            
            # 初始化推荐引擎
            engine = RecommendationEngine()
            
            # 生成推荐
            recommendations = engine.generate_recommendations(customer_data, top_factors)
            
            return JsonResponse({
                'status': 'success',
                'customer_id': data.get('customer_id', 'unknown'),
                'recommendations': recommendations
            })
        except Exception as e:
            return JsonResponse({'status': 'error', 'message': str(e)})
    return JsonResponse({'status': 'error', 'message': 'Method not allowed'})

@csrf_exempt
def list_recommendations(request):
    """推荐列表API"""
    if request.method == 'GET':
        try:
            # 这里应该实现推荐列表查询逻辑
            # 暂时返回模拟数据
            return JsonResponse({
                'status': 'success',
                'recommendations': [
                    {
                        'id': 1,
                        'customer_id': '123',
                        'action': 'Offer contract renewal discount',
                        'status': 'pending',
                        'created_at': '2026-03-29T10:00:00'
                    },
                    {
                        'id': 2,
                        'customer_id': '456',
                        'action': 'Provide free tech support',
                        'status': 'executed',
                        'created_at': '2026-03-28T14:30:00'
                    }
                ]
            })
        except Exception as e:
            return JsonResponse({'status': 'error', 'message': str(e)})
    return JsonResponse({'status': 'error', 'message': 'Method not allowed'})

@csrf_exempt
def execute_intervention(request):
    """执行干预API"""
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            # 这里应该实现干预执行逻辑
            # 暂时返回模拟数据
            return JsonResponse({
                'status': 'success',
                'intervention_id': 1,
                'customer_id': data.get('customer_id', 'unknown'),
                'action': data.get('action', 'unknown'),
                'status': 'executed',
                'execution_time': '2026-03-29T11:00:00'
            })
        except Exception as e:
            return JsonResponse({'status': 'error', 'message': str(e)})
    return JsonResponse({'status': 'error', 'message': 'Method not allowed'})

@csrf_exempt
def track_intervention(request):
    """跟踪干预API"""
    if request.method == 'GET':
        try:
            intervention_id = request.GET.get('intervention_id')
            # 这里应该实现干预跟踪逻辑
            # 暂时返回模拟数据
            return JsonResponse({
                'status': 'success',
                'intervention_id': intervention_id,
                'customer_id': '123',
                'action': 'Offer contract renewal discount',
                'status': 'completed',
                'execution_time': '2026-03-29T11:00:00',
                'outcome': 'success',
                'churn_probability_before': 0.78,
                'churn_probability_after': 0.45,
                'feedback': 'Customer accepted the offer'
            })
        except Exception as e:
            return JsonResponse({'status': 'error', 'message': str(e)})
    return JsonResponse({'status': 'error', 'message': 'Method not allowed'})

@csrf_exempt
def evaluate_recommendation(request):
    """评估推荐措施API"""
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            recommendation = data.get('recommendation', {})
            customer_data = data.get('customer_data', {})
            
            # 初始化推荐引擎
            engine = RecommendationEngine()
            
            # 评估推荐措施
            evaluation = engine.evaluate_recommendation(recommendation, customer_data)
            
            return JsonResponse({
                'status': 'success',
                'evaluation': evaluation
            })
        except Exception as e:
            return JsonResponse({'status': 'error', 'message': str(e)})
    return JsonResponse({'status': 'error', 'message': 'Method not allowed'})
