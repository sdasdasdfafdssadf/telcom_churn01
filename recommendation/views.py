from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
import json
import logging
from .recommendation_engine import RecommendationEngine

logger = logging.getLogger(__name__)

@csrf_exempt
def generate_recommendation(request):
    """生成推荐API"""
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            customer_id = data.get('customer_id', 'unknown')
            customer_data = data.get('customer_data', {})
            top_factors = data.get('top_factors', None)
            
            logger.info(f"生成推荐请求: {customer_id}")
            
            # 转换top_factors为DataFrame
            if top_factors is not None:
                import pandas as pd
                top_factors = pd.DataFrame(top_factors)
            
            # 初始化推荐引擎
            engine = RecommendationEngine()
            
            # 生成推荐
            recommendations = engine.generate_recommendations(customer_data, top_factors)
            
            logger.info(f"推荐生成成功: {customer_id}, 推荐数量: {len(recommendations)}")
            
            return JsonResponse({
                'status': 'success',
                'customer_id': customer_id,
                'recommendations': recommendations
            })
        except json.JSONDecodeError as e:
            logger.error(f"JSON解析错误: {e}")
            return JsonResponse({'status': 'error', 'message': '无效的JSON数据'})
        except Exception as e:
            logger.error(f"生成推荐失败: {e}")
            import traceback
            logger.error(traceback.format_exc())
            return JsonResponse({'status': 'error', 'message': str(e)})
    return JsonResponse({'status': 'error', 'message': 'Method not allowed'})

@csrf_exempt
def list_recommendations(request):
    """推荐列表API"""
    if request.method == 'GET':
        try:
            logger.info("获取推荐列表请求")
            
            # 这里应该实现推荐列表查询逻辑
            # 暂时返回模拟数据
            recommendations = [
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
            
            logger.info(f"推荐列表获取成功，共 {len(recommendations)} 条记录")
            
            return JsonResponse({
                'status': 'success',
                'recommendations': recommendations
            })
        except Exception as e:
            logger.error(f"获取推荐列表失败: {e}")
            import traceback
            logger.error(traceback.format_exc())
            return JsonResponse({'status': 'error', 'message': str(e)})
    return JsonResponse({'status': 'error', 'message': 'Method not allowed'})

@csrf_exempt
def execute_intervention(request):
    """执行干预API"""
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            customer_id = data.get('customer_id', 'unknown')
            action = data.get('action', 'unknown')
            
            logger.info(f"执行干预请求: {customer_id}, 操作: {action}")
            
            # 这里应该实现干预执行逻辑
            # 暂时返回模拟数据
            result = {
                'status': 'success',
                'intervention_id': 1,
                'customer_id': customer_id,
                'action': action,
                'status': 'executed',
                'execution_time': '2026-03-29T11:00:00'
            }
            
            logger.info(f"干预执行成功: {customer_id}, 操作: {action}")
            
            return JsonResponse(result)
        except json.JSONDecodeError as e:
            logger.error(f"JSON解析错误: {e}")
            return JsonResponse({'status': 'error', 'message': '无效的JSON数据'})
        except Exception as e:
            logger.error(f"执行干预失败: {e}")
            import traceback
            logger.error(traceback.format_exc())
            return JsonResponse({'status': 'error', 'message': str(e)})
    return JsonResponse({'status': 'error', 'message': 'Method not allowed'})

@csrf_exempt
def track_intervention(request):
    """跟踪干预API"""
    if request.method == 'GET':
        try:
            intervention_id = request.GET.get('intervention_id')
            
            logger.info(f"跟踪干预请求: 干预ID={intervention_id}")
            
            # 这里应该实现干预跟踪逻辑
            # 暂时返回模拟数据
            result = {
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
            }
            
            logger.info(f"干预跟踪成功: 干预ID={intervention_id}")
            
            return JsonResponse(result)
        except Exception as e:
            logger.error(f"跟踪干预失败: {e}")
            import traceback
            logger.error(traceback.format_exc())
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
            
            logger.info("评估推荐措施请求")
            
            # 初始化推荐引擎
            engine = RecommendationEngine()
            
            # 评估推荐措施
            evaluation = engine.evaluate_recommendation(recommendation, customer_data)
            
            logger.info("推荐措施评估成功")
            
            return JsonResponse({
                'status': 'success',
                'evaluation': evaluation
            })
        except json.JSONDecodeError as e:
            logger.error(f"JSON解析错误: {e}")
            return JsonResponse({'status': 'error', 'message': '无效的JSON数据'})
        except Exception as e:
            logger.error(f"评估推荐措施失败: {e}")
            import traceback
            logger.error(traceback.format_exc())
            return JsonResponse({'status': 'error', 'message': str(e)})
    return JsonResponse({'status': 'error', 'message': 'Method not allowed'})

@csrf_exempt
def recommend_interventions(request):
    """智能干预推荐API
    
    根据客户特征和流失概率，筛选最优干预措施，
    计算组合干预效果，推荐最适合的干预方案
    """
    if request.method == 'POST':
        try:
            import logging
            logger = logging.getLogger(__name__)
            
            data = json.loads(request.body)
            customer_id = data.get('customer_id', 'unknown')
            original_probability = data.get('original_probability', 0.78)
            lifetime_value = data.get('lifetime_value', 2000)
            budget = data.get('budget', 200)  # 预算限制
            
            logger.info(f"智能干预推荐请求: {customer_id}, 原始流失概率: {original_probability}")
            
            # 定义所有可用的干预措施及其效果
            all_interventions = [
                {'id': 'contract_discount', 'name': '提供合约续订折扣', 'cost': 50, 'effect': -0.25, 'factor': '合约类型'},
                {'id': 'tech_support', 'name': '提供免费技术支持', 'cost': 30, 'effect': -0.15, 'factor': '技术支持'},
                {'id': 'speed_upgrade', 'name': '免费升级网速', 'cost': 40, 'effect': -0.20, 'factor': '网络质量'},
                {'id': 'promotion', 'name': '个性化优惠活动', 'cost': 55, 'effect': -0.18, 'factor': '价格敏感性'},
                {'id': 'network_improve', 'name': '改进网络质量', 'cost': 60, 'effect': -0.22, 'factor': '网络质量'},
                {'id': 'service_optimize', 'name': '优化客服体验', 'cost': 45, 'effect': -0.18, 'factor': '客服体验'},
                {'id': 'bill_accuracy', 'name': '提高账单准确性', 'cost': 35, 'effect': -0.15, 'factor': '账单准确性'},
                {'id': 'complaint_reduce', 'name': '减少投诉处理时间', 'cost': 40, 'effect': -0.12, 'factor': '投诉历史'},
                {'id': 'family_package', 'name': '提供家庭套餐优惠', 'cost': 50, 'effect': -0.10, 'factor': '家庭状况'},
                {'id': 'usage_increase', 'name': '增加服务使用频率', 'cost': 25, 'effect': -0.08, 'factor': '服务使用频率'},
                {'id': 'payment_optimize', 'name': '优化支付方式', 'cost': 20, 'effect': -0.05, 'factor': '支付方式'},
                {'id': 'young_discount', 'name': '针对年轻客户的优惠', 'cost': 35, 'effect': -0.07, 'factor': '客户年龄'},
                {'id': 'rural_service', 'name': '针对农村地区的服务优化', 'cost': 45, 'effect': -0.09, 'factor': '地理位置'},
                {'id': 'upgrade_encourage', 'name': '鼓励升级行为', 'cost': 45, 'effect': -0.10, 'factor': '升级/降级行为'},
                {'id': 'device_protect', 'name': '提供设备保护服务', 'cost': 30, 'effect': -0.07, 'factor': '设备保护'},
                {'id': 'security_service', 'name': '提供在线安全服务', 'cost': 25, 'effect': -0.06, 'factor': '在线安全'}
            ]
            
            # 改进的ROI计算模型
            # 调整客户终身价值：注重较短周期的价值，避免过于理想的长期预测
            # 假设客户平均生命周期为12个月（1年），折现率为12%
            discount_factor = 1 / (1 + 0.12/12) ** 12  # 12个月的折现因子
            # 进一步调整：只考虑6个月的价值，更保守的估计
            short_term_factor = 0.6  # 只考虑6个月的价值
            adjusted_lifetime_value = lifetime_value * discount_factor * short_term_factor
            
            # 考虑干预措施的实施概率（假设为85%）
            implementation_probability = 0.85
            
            # 考虑干预措施的长期效果衰减（假设第一年效果为100%，第二年为60%）
            long_term_effect = 0.8  # 平均长期效果因子
            
            # 计算每个干预措施的ROI和性价比
            for intervention in all_interventions:
                risk_reduction = abs(intervention['effect'])
                # 计算调整后的预期收益
                expected_benefit = risk_reduction * adjusted_lifetime_value * original_probability * implementation_probability * long_term_effect
                # 考虑间接成本（直接成本的30%）
                total_cost = intervention['cost'] * 1.3
                intervention['roi'] = (expected_benefit - total_cost) / total_cost if total_cost > 0 else 0
                # 限制ROI的合理范围
                intervention['roi'] = max(-1, min(5, intervention['roi']))
                intervention['efficiency'] = risk_reduction / total_cost if total_cost > 0 else 0
                intervention['expected_benefit'] = expected_benefit
                intervention['total_cost'] = total_cost
            
            # 筛选：根据效果大小筛选前8个最有效的单一干预
            top_single_interventions = sorted(all_interventions, key=lambda x: x['effect'], reverse=False)[:8]
            
            # 计算组合干预效果
            def calculate_combined_effect(interventions):
                """计算组合干预效果，考虑因素间的协同效应"""
                if not interventions:
                    return 0
                
                # 基础效果累加
                base_effect = sum(i['effect'] for i in interventions)
                
                # 协同效应：不同因素间的组合会产生额外效果
                synergy_bonus = 0
                factors = [i['factor'] for i in interventions]
                
                # 定义协同效应组合
                synergy_pairs = [
                    (['网络质量', '技术支持'], 0.05),
                    (['客服体验', '投诉历史'], 0.04),
                    (['合约类型', '价格敏感性'], 0.03),
                    (['家庭状况', '服务使用频率'], 0.03),
                    (['账单准确性', '支付方式'], 0.02)
                ]
                
                for pair, bonus in synergy_pairs:
                    if all(f in factors for f in pair):
                        synergy_bonus += bonus
                
                # 边际效应递减：干预措施越多，边际效果递减
                diminishing_factor = 1 - (len(interventions) - 1) * 0.05
                diminishing_factor = max(0.6, diminishing_factor)  # 最低保留60%效果
                
                combined_effect = (base_effect + synergy_bonus) * diminishing_factor
                return max(-0.85, combined_effect)  # 最大效果不超过-85%
            
            # 生成组合干预方案
            combination_scenarios = []
            
            # 方案1：最优单一干预
            best_single = top_single_interventions[0]
            combination_scenarios.append({
                'name': '最优单一干预',
                'type': 'single',
                'interventions': [best_single],
                'total_cost': best_single['cost'],
                'combined_effect': best_single['effect'],
                'synergy_bonus': 0
            })
            
            # 方案2：双干预组合（最优性价比）
            best_pair = None
            best_pair_efficiency = 0
            for i in range(len(top_single_interventions)):
                for j in range(i+1, len(top_single_interventions)):
                    pair = [top_single_interventions[i], top_single_interventions[j]]
                    combined_effect = calculate_combined_effect(pair)
                    total_cost = sum(p['cost'] for p in pair)
                    efficiency = abs(combined_effect) / total_cost
                    if efficiency > best_pair_efficiency and total_cost <= budget:
                        best_pair_efficiency = efficiency
                        best_pair = {
                            'name': '双干预组合',
                            'type': 'pair',
                            'interventions': pair,
                            'total_cost': total_cost,
                            'combined_effect': combined_effect,
                            'synergy_bonus': combined_effect - sum(p['effect'] for p in pair)
                        }
            
            if best_pair:
                combination_scenarios.append(best_pair)
            
            # 方案3：三干预组合（全面优化）
            best_triple = None
            best_triple_score = 0
            for i in range(len(top_single_interventions)):
                for j in range(i+1, len(top_single_interventions)):
                    for k in range(j+1, len(top_single_interventions)):
                        triple = [top_single_interventions[i], top_single_interventions[j], top_single_interventions[k]]
                        combined_effect = calculate_combined_effect(triple)
                        total_cost = sum(t['cost'] for t in triple)
                        
                        # 评分：考虑效果、成本和覆盖因素多样性
                        factors_covered = len(set(t['factor'] for t in triple))
                        score = abs(combined_effect) * factors_covered / (total_cost / 100)
                        
                        if score > best_triple_score and total_cost <= budget * 1.2:  # 允许略微超预算
                            best_triple_score = score
                            best_triple = {
                                'name': '三干预组合',
                                'type': 'triple',
                                'interventions': triple,
                                'total_cost': total_cost,
                                'combined_effect': combined_effect,
                                'synergy_bonus': combined_effect - sum(t['effect'] for t in triple),
                                'factors_covered': factors_covered
                            }
            
            if best_triple:
                combination_scenarios.append(best_triple)
            
            # 方案4：预算内最优组合（动态规划思路的简化版）
            budget_optimal = None
            best_budget_roi = 0
            
            # 尝试不同数量的组合
            for num_interventions in range(2, 6):
                # 选择前num_interventions个最具成本效益的干预
                candidates = sorted(top_single_interventions, 
                                  key=lambda x: x['efficiency'], reverse=True)[:num_interventions]
                
                total_cost = sum(c['cost'] for c in candidates)
                if total_cost <= budget:
                    combined_effect = calculate_combined_effect(candidates)
                    final_probability = max(0, original_probability + combined_effect)
                    risk_reduction = original_probability - final_probability
                    expected_benefit = risk_reduction * lifetime_value
                    roi = (expected_benefit - total_cost) / total_cost if total_cost > 0 else 0
                    
                    if roi > best_budget_roi:
                        best_budget_roi = roi
                        budget_optimal = {
                            'name': f'预算内最优组合({num_interventions}项)',
                            'type': 'budget_optimal',
                            'interventions': candidates,
                            'total_cost': total_cost,
                            'combined_effect': combined_effect,
                            'final_probability': final_probability,
                            'risk_reduction': risk_reduction,
                            'expected_benefit': expected_benefit,
                            'roi': roi,
                            'synergy_bonus': combined_effect - sum(c['effect'] for c in candidates)
                        }
            
            if budget_optimal:
                combination_scenarios.append(budget_optimal)
            
            # 计算每个方案的最终结果
            for scenario in combination_scenarios:
                combined_effect = scenario['combined_effect']
                final_probability = max(0, min(1, original_probability + combined_effect))
                risk_reduction = original_probability - final_probability
                
                # 计算调整后的预期收益（使用之前定义的参数）
                # 注重较短周期的价值，避免过于理想的长期预测
                expected_benefit = risk_reduction * adjusted_lifetime_value * implementation_probability * long_term_effect
                
                # 考虑间接成本（直接成本的30%）
                total_cost = scenario['total_cost'] * 1.3
                
                # 计算ROI
                roi = (expected_benefit - total_cost) / total_cost if total_cost > 0 else 0
                
                # 限制ROI的合理范围
                roi = max(-1, min(5, roi))
                
                scenario['final_probability'] = final_probability
                scenario['risk_reduction'] = risk_reduction
                scenario['expected_benefit'] = expected_benefit
                scenario['roi'] = roi
                scenario['total_cost'] = total_cost  # 更新为包含间接成本的总成本
                scenario['efficiency'] = risk_reduction / total_cost if total_cost > 0 else 0
            
            # 选择最优推荐方案
            # 评分标准：ROI(40%) + 风险降低(30%) + 成本效益(20%) + 协同效应(10%)
            def calculate_score(scenario):
                roi_score = min(scenario['roi'] / 5, 1) * 0.4  # ROI最高5倍得满分
                risk_score = scenario['risk_reduction'] / original_probability * 0.3
                efficiency_score = min(scenario['efficiency'] * 1000, 1) * 0.2
                synergy_score = abs(scenario.get('synergy_bonus', 0)) * 2 * 0.1
                return roi_score + risk_score + efficiency_score + synergy_score
            
            for scenario in combination_scenarios:
                scenario['score'] = calculate_score(scenario)
            
            # 按评分排序
            combination_scenarios.sort(key=lambda x: x['score'], reverse=True)
            
            # 最优推荐
            best_recommendation = combination_scenarios[0] if combination_scenarios else None
            
            return JsonResponse({
                'status': 'success',
                'customer_id': customer_id,
                'original_probability': original_probability,
                'lifetime_value': lifetime_value,
                'budget': budget,
                'top_single_interventions': top_single_interventions[:5],
                'combination_scenarios': combination_scenarios,
                'best_recommendation': best_recommendation,
                'total_scenarios': len(combination_scenarios)
            })
        except Exception as e:
            import logging
            logger = logging.getLogger(__name__)
            logger.error(f"智能干预推荐失败: {e}")
            import traceback
            logger.error(traceback.format_exc())
            return JsonResponse({'status': 'error', 'message': str(e)})
    return JsonResponse({'status': 'error', 'message': 'Method not allowed'})
