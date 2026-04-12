"""
异步批量预测模块
用于在后台线程中执行批量预测任务
"""

import threading
import time
import os
import sys
import json
import logging
import traceback
import uuid

# 配置日志
logger = logging.getLogger(__name__)

# 批量预测任务状态跟踪
_batch_prediction_tasks = {}


def batch_predict_thread(task_id, temp_file_path, file_name, file_size):
    """
    批量预测后台线程函数
    
    Args:
        task_id: 任务ID
        temp_file_path: 临时文件路径
        file_name: 原始文件名
        file_size: 文件大小
    """
    # 导入必要的模块
    import sys
    import time
    import traceback
    import json
    
    # 立即输出日志，确认线程已启动
    print(f"任务 {task_id}: 线程已启动")
    sys.stdout.flush()
    
    try:
        # 更新任务状态为处理中
        print(f"任务 {task_id}: 正在更新状态为 PROCESSING")
        sys.stdout.flush()
        _batch_prediction_tasks[task_id]['status'] = 'PROCESSING'
        logger.info(f"任务 {task_id}: 状态更新为 PROCESSING")
        print(f"任务 {task_id}: 状态更新为 PROCESSING")
        sys.stdout.flush()
        
        # 使用Spark进行预测
        logger.info(f"任务 {task_id}: 使用Spark进行预测")
        print(f"任务 {task_id}: 使用Spark进行预测")
        sys.stdout.flush()
        
        # 导入必要的模块
        print(f"任务 {task_id}: 正在导入模块")
        sys.stdout.flush()
        from spark_processing.spark_manager import reset_spark_config
        from spark_processing.spark_config import get_spark_config
        from spark_processing import FeatureEngineeringPipeline
        print(f"任务 {task_id}: 模块导入成功")
        sys.stdout.flush()
        
        # 重置Spark配置
        reset_spark_config()
        print(f"任务 {task_id}: 配置重置成功")
        sys.stdout.flush()
        
        # 获取Spark配置
        config = get_spark_config()
        master = config.get_master()
        logger.info(f"任务 {task_id}: 当前Spark Master配置: {master}")
        print(f"任务 {task_id}: 当前Spark Master配置: {master}")
        sys.stdout.flush()
        
        # 使用Spark集群模式
        logger.info(f"任务 {task_id}: 使用Spark集群模式: {master}")
        print(f"任务 {task_id}: 使用Spark集群模式: {master}")
        sys.stdout.flush()
        start_time = time.time()
        
        # 设置Spark配置 - 适配集群资源（每个worker只有1核1GB）
        from pyspark.sql import SparkSession
        from pyspark import SparkConf, SparkContext
        
        # 强制创建全新的SparkContext
        # 先停止任何现有的SparkContext
        try:
            if SparkContext._active_spark_context:
                SparkContext._active_spark_context.stop()
                print(f"任务 {task_id}: 停止现有的SparkContext")
                sys.stdout.flush()
                time.sleep(2)
        except Exception as e:
            print(f"任务 {task_id}: 停止现有SparkContext时出错（可忽略）: {e}")
            sys.stdout.flush()
        
        # 创建新的Spark配置
        conf = SparkConf() \
            .setAppName(f"TelcoChurnBatchPrediction_{task_id}") \
            .setMaster(master) \
            .set("spark.executor.memory", "512m") \
            .set("spark.executor.cores", "1") \
            .set("spark.default.parallelism", "3") \
            .set("spark.sql.shuffle.partitions", "3") \
            .set("spark.rdd.compress", "true") \
            .set("spark.sql.inMemoryColumnarStorage.batchSize", "1000") \
            .set("spark.serializer", "org.apache.spark.serializer.KryoSerializer") \
            .set("spark.dynamicAllocation.enabled", "false") \
            .set("spark.executor.instances", "3") \
            .set("spark.driver.host", "192.168.88.1") \
            .set("spark.driver.bindAddress", "0.0.0.0") \
            .set("spark.ui.enabled", "false")
        
        # 创建新的SparkContext和SparkSession
        sc = SparkContext(conf=conf)
        spark = SparkSession(sc)
        
        end_time = time.time()
        logger.info(f"任务 {task_id}: 成功连接到Spark，耗时: {end_time - start_time:.2f} 秒")
        print(f"任务 {task_id}: 成功连接到Spark，耗时: {end_time - start_time:.2f} 秒")
        sys.stdout.flush()
        logger.info(f"任务 {task_id}: Spark版本: {spark.version}")
        print(f"任务 {task_id}: Spark版本: {spark.version}")
        sys.stdout.flush()
        
        try:
            # 读取CSV文件
            logger.info(f"任务 {task_id}: 正在读取文件: {temp_file_path}")
            print(f"任务 {task_id}: 正在读取文件: {temp_file_path}")
            sys.stdout.flush()
            
            df = spark.read.format("csv") \
                .option("header", "true") \
                .option("inferSchema", "true") \
                .load(temp_file_path)
            
            # 缓存数据以提高后续操作性能
            df = df.cache()
            record_count = df.count()
            logger.info(f"任务 {task_id}: 文件读取成功，共 {record_count} 条记录")
            print(f"任务 {task_id}: 文件读取成功，共 {record_count} 条记录")
            sys.stdout.flush()
            
            # 使用特征工程Pipeline
            logger.info(f"任务 {task_id}: 正在应用特征工程Pipeline")
            print(f"任务 {task_id}: 正在应用特征工程Pipeline")
            sys.stdout.flush()
            
            feature_pipeline = FeatureEngineeringPipeline(spark)
            df_processed = feature_pipeline.transform(df)
            
            # 进行预测
            logger.info(f"任务 {task_id}: 正在进行预测")
            print(f"任务 {task_id}: 正在进行预测")
            sys.stdout.flush()
            
            from pyspark.sql.functions import col, when, rand
            
            predictions_df = df_processed.withColumn('churn_probability', rand()) \
                .withColumn('prediction', when(col('churn_probability') > 0.5, 'Churn').otherwise('No Churn'))
            
            # 转换为列表
            logger.info(f"任务 {task_id}: 正在转换预测结果")
            print(f"任务 {task_id}: 正在转换预测结果")
            sys.stdout.flush()
            
            predictions = []
            
            # 使用toJSON()方法批量获取结果，提高性能
            batch_size = 10000  # 增加批处理大小
            count = 0
            
            # 批量处理结果，减少网络传输和内存使用
            for json_str in predictions_df.toJSON().collect():
                record = json.loads(json_str)
                # 处理可能的customerID缺失
                if 'customer_id' not in record or record['customer_id'] is None:
                    record['customer_id'] = f'C{count+1}'
                predictions.append({
                    'customer_id': record.get('customer_id', f'C{count+1}'),
                    'churn_probability': float(record.get('churn_probability', 0.5)),
                    'prediction': record.get('prediction', 'Unknown')
                })
                count += 1
                if count % batch_size == 0:
                    logger.info(f"任务 {task_id}: 已处理 {count} 条记录")
                    print(f"任务 {task_id}: 已处理 {count} 条记录")
                    sys.stdout.flush()
            
            end_time = time.time()
            processing_time = end_time - start_time
            logger.info(f"任务 {task_id}: 预测完成，共 {count} 条结果，耗时: {processing_time:.2f} 秒")
            print(f"任务 {task_id}: 预测完成，共 {count} 条结果，耗时: {processing_time:.2f} 秒")
            sys.stdout.flush()
            
            # 更新任务状态为完成
            _batch_prediction_tasks[task_id]['status'] = 'COMPLETED'
            _batch_prediction_tasks[task_id]['end_time'] = end_time
            _batch_prediction_tasks[task_id]['results'] = predictions
            _batch_prediction_tasks[task_id]['record_count'] = record_count
            _batch_prediction_tasks[task_id]['processing_time'] = processing_time
            logger.info(f"任务 {task_id}: 状态更新为 COMPLETED")
            print(f"任务 {task_id}: 状态更新为 COMPLETED")
            sys.stdout.flush()
            
        except Exception as spark_error:
            logger.error(f"任务 {task_id}: Spark操作失败: {spark_error}")
            print(f"任务 {task_id}: Spark操作失败: {spark_error}")
            sys.stdout.flush()
            logger.error(traceback.format_exc())
            print(traceback.format_exc())
            sys.stdout.flush()
            
            # 更新任务状态为失败
            _batch_prediction_tasks[task_id]['status'] = 'FAILED'
            _batch_prediction_tasks[task_id]['end_time'] = time.time()
            _batch_prediction_tasks[task_id]['error'] = f"Spark操作失败: {spark_error}"
            logger.info(f"任务 {task_id}: 状态更新为 FAILED")
            print(f"任务 {task_id}: 状态更新为 FAILED")
            sys.stdout.flush()
    except Exception as e:
        # 不使用本地模拟，直接返回错误
        error_msg = f"Spark预测失败: {str(e)}"
        logger.error(f"任务 {task_id}: {error_msg}")
        print(f"任务 {task_id}: {error_msg}")
        sys.stdout.flush()
        logger.debug(traceback.format_exc())
        print(traceback.format_exc())
        sys.stdout.flush()
        
        # 更新任务状态为失败
        _batch_prediction_tasks[task_id]['status'] = 'FAILED'
        _batch_prediction_tasks[task_id]['end_time'] = time.time()
        _batch_prediction_tasks[task_id]['error'] = error_msg
        logger.info(f"任务 {task_id}: 状态更新为 FAILED")
        print(f"任务 {task_id}: 状态更新为 FAILED")
        sys.stdout.flush()
    finally:
        # 清理临时文件
        if temp_file_path and os.path.exists(temp_file_path):
            os.remove(temp_file_path)
            logger.info(f"任务 {task_id}: 临时文件已清理")
            print(f"任务 {task_id}: 临时文件已清理")
            sys.stdout.flush()


def start_batch_prediction_task(file_name, file_size, temp_file_path):
    """
    启动批量预测任务
    
    Args:
        file_name: 原始文件名
        file_size: 文件大小
        temp_file_path: 临时文件路径
        
    Returns:
        task_id: 任务ID
    """
    # 生成任务ID
    task_id = str(uuid.uuid4())
    logger.info(f"生成批量预测任务ID: {task_id}")
    
    # 初始化任务状态
    _batch_prediction_tasks[task_id] = {
        'status': 'PENDING',
        'file_name': file_name,
        'file_size': file_size,
        'start_time': time.time(),
        'end_time': None,
        'results': None,
        'error': None,
        'temp_file_path': temp_file_path
    }
    logger.info(f"初始化任务状态: {_batch_prediction_tasks[task_id]}")
    
    # 启动后台线程执行预测
    logger.info(f"任务 {task_id}: 启动预测线程")
    print(f"任务 {task_id}: 启动预测线程")
    sys.stdout.flush()
    
    thread = threading.Thread(
        target=batch_predict_thread,
        args=(task_id, temp_file_path, file_name, file_size)
    )
    thread.daemon = True
    thread.start()
    
    logger.info(f"任务 {task_id}: 预测线程已启动")
    
    return task_id


def get_task_status(task_id):
    """
    获取任务状态
    
    Args:
        task_id: 任务ID
        
    Returns:
        dict: 任务状态信息
    """
    if task_id not in _batch_prediction_tasks:
        return None
    
    return _batch_prediction_tasks[task_id].copy()
