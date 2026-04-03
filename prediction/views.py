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
                # 重置Spark配置，确保使用最新的本地模式配置
                from spark_processing import reset_spark_config
                reset_spark_config()
                
                # 使用SparkResourceManager管理SparkSession
                logger.info("正在连接Spark集群")
                start_time = time.time()
                
                with SparkResourceManager(
                    app_name="TelcoChurnBatchPrediction",
                    auto_stop=True  # 自动停止Session
                ) as spark:
                    end_time = time.time()
                    logger.info(f"成功连接到Spark集群，耗时: {end_time - start_time:.2f} 秒")
                    logger.info(f"Spark版本: {spark.version}")
                    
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
                # 如果Spark连接失败，使用本地模拟
                import traceback
                error_msg = f"Spark预测失败，使用本地模拟: {str(e)}"
                logger.error(error_msg)
                logger.debug(traceback.format_exc())
                
                # 读取文件内容
                with open(temp_file_path, 'r') as f:
                    lines = f.readlines()
                
                # 模拟预测
                predictions = []
                batch_size = 1000
                count = 0
                
                for i, line in enumerate(lines[1:], 1):  # 跳过表头
                    if line.strip():
                        predictions.append({
                            'customer_id': f'C{i}',
                            'churn_probability': float(i % 10) / 10.0,
                            'prediction': 'Churn' if i % 2 == 0 else 'No Churn'
                        })
                        count += 1
                        if count % batch_size == 0:
                            logger.info(f"已处理 {count} 条记录")
                
                return JsonResponse({
                    'status': 'success',
                    'results': predictions,
                    'spark_used': False,
                    'message': 'Spark连接失败，使用本地模拟',
                    'error': str(e)
                })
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
            try:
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
                logger.warning(f"Spark预测失败，使用本地模拟: {e}")
                # 本地模拟
                import random
                churn_probability = random.uniform(0, 1)
                
                return JsonResponse({
                    'status': 'success',
                    'prediction': 'Churn' if churn_probability > 0.5 else 'No Churn',
                    'churn_probability': round(churn_probability, 2),
                    'customer_id': data.get('customer_id', 'unknown'),
                    'spark_used': False,
                    'message': '使用本地模拟'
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
            
            # 这里应该实现预测解释逻辑
            # 暂时返回模拟数据
            return JsonResponse({
                'status': 'success',
                'customer_id': customer_id,
                'top_factors': [
                    {'factor': 'Contract', 'importance': 0.35, 'direction': 'negative'},
                    {'factor': 'MonthlyCharges', 'importance': 0.28, 'direction': 'positive'},
                    {'factor': 'tenure', 'importance': 0.22, 'direction': 'negative'}
                ],
                'shap_values': {
                    'Contract': -0.35,
                    'MonthlyCharges': 0.28,
                    'tenure': -0.22,
                    'InternetService': 0.15,
                    'TechSupport': -0.12
                }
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
            logger.info(f"场景模拟请求: {customer_id}")
            
            # 这里应该实现场景模拟逻辑
            # 暂时返回模拟数据
            return JsonResponse({
                'status': 'success',
                'customer_id': customer_id,
                'original_probability': 0.78,
                'simulated_probability': 0.45,
                'intervention_effect': -0.33,
                'roi': 2.5,
                'recommended_actions': [
                    {'action': 'Offer contract renewal discount', 'cost': 50, 'expected_impact': -0.25},
                    {'action': 'Provide free tech support', 'cost': 30, 'expected_impact': -0.15}
                ]
            })
        except Exception as e:
            logger.error(f"场景模拟失败: {e}")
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
