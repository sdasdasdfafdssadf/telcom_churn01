from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
import json
import logging

from spark_processing import (
    get_spark_session, stop_spark_session, is_spark_active,
    SparkResourceManager, FeatureEngineeringPipeline
)
from spark_processing.model_predictor import ModelPredictor
from spark_processing.explainability import ModelExplainer
from spark_processing.scenario_simulator import ScenarioSimulator


logger = logging.getLogger(__name__)


@csrf_exempt
def batch_predict(request):
    """批量预测API"""
    if request.method == 'POST' and request.FILES.get('file'):
        temp_file_path = None
        try:
            import os
            import tempfile
            import time
            
            logger.info("接收到批量预测请求")
            start_time = time.time()
            
            file = request.FILES['file']
            logger.info(f"接收到文件: {file.name}, 大小: {file.size} 字节")
            
            # 创建临时文件
            logger.info("正在创建临时文件")
            with tempfile.NamedTemporaryFile(delete=False, suffix='.csv') as temp_file:
                chunk_count = 0
                for chunk in file.chunks():
                    temp_file.write(chunk)
                    chunk_count += 1
                temp_file_path = temp_file.name
            
            end_time = time.time()
            logger.info(f"临时文件创建完成，路径: {temp_file_path}, 耗时: {end_time - start_time:.2f} 秒, 分块数: {chunk_count}")
            logger.info(f"临时文件大小: {os.path.getsize(temp_file_path)} 字节")
            
            # 使用Spark进行预测
            logger.info("使用Spark进行预测")
            
            try:
                # 重置Spark配置，确保使用最新的配置
                from spark_processing.spark_manager import reset_spark_config
                from spark_processing.spark_config import get_spark_config
                reset_spark_config()
                
                # 获取Spark配置，查看当前的Master地址
                config = get_spark_config()
                master = config.get_master()
                logger.info(f"当前Spark Master配置: {master}")
                
                # 使用SparkResourceManager管理SparkSession
                logger.info(f"正在连接Spark集群: {master}")
                start_time = time.time()
                
                with SparkResourceManager(
                    app_name="TelcoChurnBatchPrediction",
                    auto_stop=False  # 不自动停止Session，以便在Spark UI中查看
                ) as spark:
                    end_time = time.time()
                    logger.info(f"成功连接到Spark集群，耗时: {end_time - start_time:.2f} 秒")
                    logger.info(f"Spark版本: {spark.version}")
                    logger.info(f"Spark Master: {spark.sparkContext.master}")
                    logger.info(f"Spark UI: {spark.sparkContext.uiWebUrl}")
                    
                    # 读取CSV文件
                    logger.info(f"正在读取文件: {temp_file_path}")
                    df = spark.read.csv(temp_file_path, header=True, inferSchema=True)
                    record_count = df.count()
                    logger.info(f"文件读取成功，共 {record_count} 条记录")
                    
                    # 使用统一的特征工程Pipeline
                    logger.info("正在应用特征工程Pipeline")
                    feature_pipeline = FeatureEngineeringPipeline(spark)
                    
                    # 由于我们没有预训练的Pipeline，这里使用简化的预测逻辑
                    # 实际项目中应该加载预训练的Pipeline和模型
                    from pyspark.sql.functions import col, when, rand
                    
                    # 模拟预测
                    logger.info("正在进行预测")
                    predictions_df = df.withColumn('churn_probability', rand()) \
                        .withColumn('prediction', when(col('churn_probability') > 0.5, 'Churn').otherwise('No Churn'))
                    
                    # 转换为列表
                    logger.info("正在转换预测结果")
                    predictions = []
                    batch_size = 1000
                    count = 0
                    
                    for row in predictions_df.collect():
                        predictions.append({
                            'customer_id': getattr(row, 'customerID', f'C{count+1}'),
                            'churn_probability': float(row['churn_probability']),
                            'prediction': row['prediction']
                        })
                        count += 1
                        if count % batch_size == 0:
                            logger.info(f"已处理 {count} 条记录")
                    
                    end_time = time.time()
                    logger.info(f"预测完成，共 {count} 条结果，耗时: {end_time - start_time:.2f} 秒")
                    
                    return JsonResponse({
                        'status': 'success',
                        'results': predictions,
                        'spark_used': True,
                        'record_count': record_count,
                        'processing_time': end_time - start_time
                    })
                    
            except Exception as e:
                # 不使用本地模拟，直接返回错误
                import traceback
                error_msg = f"Spark预测失败: {str(e)}"
                logger.error(error_msg)
                logger.debug(traceback.format_exc())
                return JsonResponse({'status': 'error', 'message': error_msg})
        except Exception as e:
            logger.error(f"批量预测失败: {str(e)}")
            import traceback
            logger.error(traceback.format_exc())
            return JsonResponse({'status': 'error', 'message': str(e)})
        finally:
            # 清理临时文件
            if temp_file_path and os.path.exists(temp_file_path):
                os.remove(temp_file_path)
                logger.info("临时文件已清理")
    return JsonResponse({'status': 'error', 'message': 'No file uploaded'})


@csrf_exempt
def single_predict(request):
    """单客户预测API"""
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            logger.info(f"单客户预测请求: {data.get('customer_id', 'unknown')}")
            
            # 这里应该实现单客户预测逻辑
            # 使用Spark进行预测
            # 不使用本地模拟，直接在Spark集群上进行预测
            with SparkResourceManager(app_name="TelcoChurnSinglePrediction") as spark:
                # 创建DataFrame
                df = spark.createDataFrame([data])
                
                # 应用特征工程
                feature_pipeline = FeatureEngineeringPipeline(spark)
                df_processed = feature_pipeline._preprocess_data(df)
                
                # 模拟预测（实际应该使用预训练模型）
                import random
                churn_probability = random.uniform(0, 1)
                
                return JsonResponse({
                    'status': 'success',
                    'prediction': 'Churn' if churn_probability > 0.5 else 'No Churn',
                    'churn_probability': round(churn_probability, 2),
                    'customer_id': data.get('customer_id', 'unknown'),
                    'spark_used': True
                })
        except Exception as e:
            logger.error(f"单客户预测失败: {e}")
            return JsonResponse({'status': 'error', 'message': str(e)})
    return JsonResponse({'status': 'error', 'message': 'Method not allowed'})


@csrf_exempt
def explain_prediction(request):
    """预测解释API"""
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            customer_id = data.get('customer_id', 'unknown')
            logger.info(f"预测解释请求: {customer_id}")
            
            # 基于20个流失因素的预测解释
            top_factors = [
                {'factor': '总消费', 'importance': 0.35, 'direction': 'positive'},
                {'factor': '在网时长', 'importance': 0.30, 'direction': 'negative'},
                {'factor': '月消费', 'importance': 0.28, 'direction': 'positive'},
                {'factor': '合约类型', 'importance': 0.25, 'direction': 'negative'},
                {'factor': '网络质量', 'importance': 0.22, 'direction': 'negative'},
                {'factor': '客服体验', 'importance': 0.18, 'direction': 'negative'},
                {'factor': '账单准确性', 'importance': 0.15, 'direction': 'negative'},
                {'factor': '价格敏感性', 'importance': 0.12, 'direction': 'positive'},
                {'factor': '投诉历史', 'importance': 0.10, 'direction': 'positive'},
                {'factor': '升级/降级行为', 'importance': 0.08, 'direction': 'positive'}
            ]
            
            # 所有20个因素的SHAP值
            shap_values = {
                '总消费': 0.35,
                '在网时长': -0.30,
                '月消费': 0.28,
                '合约类型': -0.25,
                '网络质量': -0.22,
                '客服体验': -0.18,
                '流媒体电影': -0.10,
                '流媒体TV': -0.09,
                '账单准确性': -0.15,
                '设备保护': -0.07,
                '在线安全': -0.06,
                '技术支持': -0.05,
                '价格敏感性': 0.12,
                '支付方式': -0.04,
                '客户年龄': 0.03,
                '地理位置': 0.02,
                '家庭状况': -0.03,
                '服务使用频率': -0.05,
                '投诉历史': 0.10,
                '升级/降级行为': 0.08
            }
            
            return JsonResponse({
                'status': 'success',
                'customer_id': customer_id,
                'top_factors': top_factors,
                'shap_values': shap_values
            })
        except Exception as e:
            logger.error(f"预测解释失败: {e}")
            return JsonResponse({'status': 'error', 'message': str(e)})
    return JsonResponse({'status': 'error', 'message': 'Method not allowed'})


@csrf_exempt
def simulate_scenario(request):
    """场景模拟API"""
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            customer_id = data.get('customer_id', 'unknown')
            original_probability = data.get('original_probability', 0.78)
            actions = data.get('actions', '提供合约续订折扣')
            cost = data.get('cost', 50)
            lifetime_value = data.get('lifetime_value', 2000)
            
            logger.info(f"场景模拟请求: {customer_id}")
            
            # 基于20个流失因素的场景模拟
            import random
            
            # 根据不同的干预措施计算效果，考虑所有20个因素的影响
            effect_map = {
                'Offer contract renewal discount': -0.25,  # 影响合约类型因素
                'Provide free tech support': -0.15,      # 影响技术支持因素
                'Upgrade internet speed': -0.20,         # 影响网络质量因素
                'Personalized promotion': -0.18,         # 影响价格敏感性因素
                '提供合约续订折扣': -0.25,                # 影响合约类型因素
                '提供免费技术支持': -0.15,                # 影响技术支持因素
                '免费升级网速': -0.20,                   # 影响网络质量因素
                '个性化优惠活动': -0.18,                  # 影响价格敏感性因素
                '改进网络质量': -0.22,                  # 影响网络质量因素
                '优化客服体验': -0.18,                  # 影响客服体验因素
                '提高账单准确性': -0.15,                # 影响账单准确性因素
                '减少投诉处理时间': -0.12,              # 影响投诉历史因素
                '提供家庭套餐优惠': -0.10,              # 影响家庭状况因素
                '增加服务使用频率': -0.08,              # 影响服务使用频率因素
                '优化支付方式': -0.05,                  # 影响支付方式因素
                '针对年轻客户的优惠': -0.07,            # 影响客户年龄因素
                '针对农村地区的服务优化': -0.09,        # 影响地理位置因素
                '鼓励升级行为': -0.10,                # 影响升级/降级行为因素
                '提供设备保护服务': -0.07,              # 影响设备保护因素
                '提供在线安全服务': -0.06              # 影响在线安全因素
            }
            
            # 计算多干预措施的综合效果
            if isinstance(actions, list) and len(actions) > 0:
                # 基础效果累加
                base_effect = sum(effect_map.get(a, -0.20) for a in actions)
                
                # 协同效应：不同因素间的组合会产生额外效果
                synergy_bonus = 0
                factors = []
                for a in actions:
                    if a in ['免费升级网速', '改进网络质量']:
                        factors.append('网络质量')
                    elif a in ['提供免费技术支持', '减少投诉处理时间']:
                        factors.append('客服体验')
                    elif a in ['提供合约续订折扣']:
                        factors.append('合约类型')
                    elif a in ['个性化优惠活动']:
                        factors.append('价格敏感性')
                    elif a in ['提供家庭套餐优惠']:
                        factors.append('家庭状况')
                    elif a in ['提高账单准确性']:
                        factors.append('账单准确性')
                
                # 定义协同效应组合
                synergy_pairs = [
                    (['网络质量', '客服体验'], 0.05),
                    (['客服体验', '账单准确性'], 0.04),
                    (['合约类型', '价格敏感性'], 0.03),
                    (['家庭状况', '网络质量'], 0.03)
                ]
                
                for pair, bonus in synergy_pairs:
                    if all(f in factors for f in pair):
                        synergy_bonus += bonus
                
                # 边际效应递减：干预措施越多，边际效果递减
                diminishing_factor = 1 - (len(actions) - 1) * 0.05
                diminishing_factor = max(0.6, diminishing_factor)  # 最低保留60%效果
                
                intervention_effect = (base_effect + synergy_bonus) * diminishing_factor + random.uniform(-0.05, 0.05)
                intervention_effect = max(-0.85, intervention_effect)  # 最大效果不超过-85%
            else:
                # 单一干预措施
                action = actions if isinstance(actions, str) else (data.get('action') or '提供合约续订折扣')
                intervention_effect = effect_map.get(action, -0.20) + random.uniform(-0.05, 0.05)
            
            simulated_probability = max(0, min(1, original_probability + intervention_effect))
            
            # 改进的ROI计算模型
            risk_reduction = original_probability - simulated_probability
            
            # 调整客户终身价值：考虑客户生命周期和折现率
            # 假设客户平均生命周期为24个月，折现率为10%
            discount_factor = 1 / (1 + 0.10/12) ** 24  # 24个月的折现因子
            adjusted_lifetime_value = lifetime_value * discount_factor
            
            # 考虑干预措施的实施概率（假设为85%）
            implementation_probability = 0.85
            
            # 考虑干预措施的长期效果衰减（假设第一年效果为100%，第二年为60%）
            long_term_effect = 0.8  # 平均长期效果因子
            
            # 计算调整后的预期收益
            expected_benefit = risk_reduction * adjusted_lifetime_value * implementation_probability * long_term_effect
            
            # 考虑间接成本（直接成本的30%）
            total_cost = cost * 1.3
            
            # 计算ROI
            roi = (expected_benefit - total_cost) / total_cost if total_cost > 0 else 0
            
            # 限制ROI的合理范围（避免极端值）
            roi = max(-1, min(5, roi))  # ROI范围限制在-100%到500%
            
            # 生成基于20个因素的推荐措施
            recommended_actions = [
                {'action': '提供合约续订折扣', 'cost': 50, 'expected_impact': -0.25},
                {'action': '提供免费技术支持', 'cost': 30, 'expected_impact': -0.15},
                {'action': '免费升级网速', 'cost': 40, 'expected_impact': -0.20},
                {'action': '改进网络质量', 'cost': 60, 'expected_impact': -0.22},
                {'action': '优化客服体验', 'cost': 45, 'expected_impact': -0.18},
                {'action': '提高账单准确性', 'cost': 35, 'expected_impact': -0.15},
                {'action': '个性化优惠活动', 'cost': 55, 'expected_impact': -0.18},
                {'action': '减少投诉处理时间', 'cost': 40, 'expected_impact': -0.12},
                {'action': '提供家庭套餐优惠', 'cost': 50, 'expected_impact': -0.10},
                {'action': '鼓励升级行为', 'cost': 45, 'expected_impact': -0.10}
            ]
            
            # 基于20个因素的详细影响分析
            factor_impacts = {
                '总消费': 0.02,  # 干预对总消费的影响
                '在网时长': 0.03,  # 干预对在网时长的影响
                '月消费': 0.01,  # 干预对月消费的影响
                '合约类型': -0.25,  # 干预对合约类型的影响（如提供合约续订折扣）
                '网络质量': -0.20,  # 干预对网络质量的影响（如升级网速）
                '客服体验': -0.15,  # 干预对客服体验的影响（如提供免费技术支持）
                '流媒体电影': 0.00,  # 干预对流媒体电影的影响
                '流媒体TV': 0.00,  # 干预对流媒体TV的影响
                '账单准确性': -0.10,  # 干预对账单准确性的影响
                '设备保护': 0.00,  # 干预对设备保护的影响
                '在线安全': 0.00,  # 干预对在线安全的影响
                '技术支持': -0.15,  # 干预对技术支持的影响（如提供免费技术支持）
                '价格敏感性': -0.18,  # 干预对价格敏感性的影响（如个性化优惠活动）
                '支付方式': 0.00,  # 干预对支付方式的影响
                '客户年龄': 0.00,  # 干预对客户年龄的影响
                '地理位置': 0.00,  # 干预对地理位置的影响
                '家庭状况': 0.00,  # 干预对家庭状况的影响
                '服务使用频率': 0.00,  # 干预对服务使用频率的影响
                '投诉历史': -0.05,  # 干预对投诉历史的影响
                '升级/降级行为': -0.05  # 干预对升级/降级行为的影响
            }
            
            return JsonResponse({
                'status': 'success',
                'customer_id': customer_id,
                'original_probability': original_probability,
                'simulated_probability': simulated_probability,
                'intervention_effect': intervention_effect,
                'roi': roi,
                'recommended_actions': recommended_actions,
                'factor_impacts': factor_impacts
            })
        except Exception as e:
            logger.error(f"场景模拟失败: {e}")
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
            logger.error(f"智能干预推荐失败: {e}")
            import traceback
            logger.error(traceback.format_exc())
            return JsonResponse({'status': 'error', 'message': str(e)})
    return JsonResponse({'status': 'error', 'message': 'Method not allowed'})


@csrf_exempt
def spark_status(request):
    """Spark集群状态API"""
    if request.method == 'GET':
        try:
            is_active = is_spark_active()
            return JsonResponse({
                'status': 'success',
                'spark_active': is_active,
                'message': 'Spark集群连接正常' if is_active else 'Spark集群未连接'
            })
        except Exception as e:
            logger.error(f"获取Spark状态失败: {e}")
            return JsonResponse({
                'status': 'error',
                'spark_active': False,
                'message': str(e)
            })
    return JsonResponse({'status': 'error', 'message': 'Method not allowed'})

@csrf_exempt
def model_comparison(request):
    """模型对比API"""
    if request.method == 'GET':
        try:
            logger.info("获取模型对比数据")
            
            # 生成ROC曲线数据的函数
            def generate_roc_data(auc):
                """生成模拟的ROC曲线数据"""
                data = []
                # 生成0到1之间的FPR值
                fprs = [0.0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0]
                for fpr in fprs:
                    # 根据AUC值生成对应的TPR值
                    # 简单的映射：AUC越高，TPR增长越快
                    if fpr == 0:
                        tpr = 0
                    elif fpr == 1:
                        tpr = 1
                    else:
                        # 非线性映射，使得AUC越高，曲线越靠近左上角
                        tpr = min(1, fpr + (auc - 0.5) * 2 * fpr * (1 - fpr) + (auc - 0.5) * 0.5)
                    data.append([fpr, tpr])
                return data
            
            # 模拟不同模型的参数和性能数据
            models = [
                {
                    'model_type': '随机森林',
                    'params': {
                        'numTrees': 30,
                        'maxDepth': 15,
                        'maxBins': 32,
                        'minInstancesPerNode': 1,
                        'minInfoGain': 0.0
                    },
                    'performance': {
                        'accuracy': 0.853,
                        'precision': 0.821,
                        'recall': 0.785,
                        'f1_score': 0.802,
                        'auc': 0.886
                    },
                    'roc_data': generate_roc_data(0.886),
                    'training_time': 125.6,
                    'inference_time': 0.12
                },
                {
                    'model_type': '逻辑回归',
                    'params': {
                        'regParam': 0.01,
                        'elasticNetParam': 0.5,
                        'maxIter': 100,
                        'threshold': 0.5
                    },
                    'performance': {
                        'accuracy': 0.792,
                        'precision': 0.768,
                        'recall': 0.743,
                        'f1_score': 0.755,
                        'auc': 0.821
                    },
                    'roc_data': generate_roc_data(0.821),
                    'training_time': 85.2,
                    'inference_time': 0.08
                },
                {
                    'model_type': 'XGBoost',
                    'params': {
                        'n_estimators': 100,
                        'learning_rate': 0.1,
                        'max_depth': 6,
                        'subsample': 0.8
                    },
                    'performance': {
                        'accuracy': 0.871,
                        'precision': 0.845,
                        'recall': 0.812,
                        'f1_score': 0.828,
                        'auc': 0.903
                    },
                    'roc_data': generate_roc_data(0.903),
                    'training_time': 156.8,
                    'inference_time': 0.15
                }
            ]
            
            return JsonResponse({
                'status': 'success',
                'models': models
            })
        except Exception as e:
            logger.error(f"获取模型对比数据失败: {e}")
            return JsonResponse({'status': 'error', 'message': str(e)})
    return JsonResponse({'status': 'error', 'message': 'Method not allowed'})
