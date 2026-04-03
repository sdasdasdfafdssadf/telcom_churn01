#!/usr/bin/env python3
"""
模型训练脚本
使用Spark训练多个预测模型并持久化
"""

import os
import logging
from datetime import datetime

from pyspark.sql import SparkSession
from pyspark.ml import Pipeline
from pyspark.ml.feature import (
    StringIndexer, OneHotEncoder, VectorAssembler,
    StandardScaler, Imputer
)
from pyspark.ml.classification import (
    RandomForestClassifier,
    LogisticRegression,
    GBTClassifier
)
from pyspark.ml.evaluation import BinaryClassificationEvaluator

from spark_processing.spark_manager import get_spark_session
from spark_processing.feature_pipeline import FeatureEngineeringPipeline

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

def train_models():
    """
    训练多个模型并持久化
    """
    try:
        # 获取Spark会话
        spark = get_spark_session(app_name="TelcoChurnModelTraining")
        logger.info(f"Spark版本: {spark.version}")
        
        # 读取数据
        # 检查是本地模式还是集群模式
        master = spark.sparkContext.master
        if 'local' in master:
            data_path = "data/Telco-Customer-Churn.csv"
        else:
            # 在集群模式下，使用HDFS路径
            data_path = "hdfs://192.168.88.101:9870/user/telco/data/Telco-Customer-Churn.csv"
        
        logger.info(f"正在读取数据: {data_path}")
        df = spark.read.csv(data_path, header=True, inferSchema=True)
        logger.info(f"数据读取成功，共 {df.count()} 条记录")
        
        # 数据预处理
        logger.info("开始数据预处理")
        feature_pipeline = FeatureEngineeringPipeline(spark)
        df_processed = feature_pipeline._preprocess_data(df)
        
        # 划分训练集和测试集
        train_df, test_df = df_processed.randomSplit([0.8, 0.2], seed=42)
        logger.info(f"训练集: {train_df.count()} 条，测试集: {test_df.count()} 条")
        
        # 创建特征工程Pipeline
        logger.info("创建特征工程Pipeline")
        pipeline = feature_pipeline.create_pipeline()
        
        # 定义模型列表
        models = [
            ("random_forest", RandomForestClassifier(
                labelCol="label", 
                featuresCol="features",
                numTrees=100,
                maxDepth=10
            )),
            ("logistic_regression", LogisticRegression(
                labelCol="label",
                featuresCol="features",
                regParam=0.01,
                elasticNetParam=0.0
            )),
            ("gbt", GBTClassifier(
                labelCol="label",
                featuresCol="features",
                maxIter=100,
                maxDepth=5
            ))
        ]
        
        # 训练并保存模型
        # 检查是本地模式还是集群模式
        master = spark.sparkContext.master
        if 'local' in master:
            models_path = "models"
            if not os.path.exists(models_path):
                os.makedirs(models_path)
        else:
            # 在集群模式下，使用HDFS路径
            models_path = "hdfs://192.168.88.101:9870/user/telco/models"
        
        logger.info(f"模型保存路径: {models_path}")
        
        results = []
        
        for model_name, model in models:
            logger.info(f"开始训练 {model_name} 模型")
            
            # 创建完整的Pipeline
            full_pipeline = Pipeline(stages=pipeline.getStages() + [model])
            
            # 训练模型
            start_time = datetime.now()
            model_pipeline = full_pipeline.fit(train_df)
            training_time = (datetime.now() - start_time).total_seconds()
            
            # 测试模型
            predictions = model_pipeline.transform(test_df)
            
            # 评估模型
            evaluator = BinaryClassificationEvaluator(
                labelCol="label",
                rawPredictionCol="rawPrediction",
                metricName="areaUnderROC"
            )
            auc = evaluator.evaluate(predictions)
            
            # 保存模型
            model_save_path = os.path.join(models_path, model_name)
            model_pipeline.write().overwrite().save(model_save_path)
            logger.info(f"{model_name} 模型保存到: {model_save_path}")
            
            # 保存特征工程Pipeline
            feature_pipeline_save_path = os.path.join(models_path, f"{model_name}_feature_pipeline")
            pipeline.write().overwrite().save(feature_pipeline_save_path)
            logger.info(f"{model_name} 特征工程Pipeline保存到: {feature_pipeline_save_path}")
            
            # 记录结果
            results.append({
                "model": model_name,
                "auc": auc,
                "training_time": training_time,
                "save_path": model_save_path
            })
            
            logger.info(f"{model_name} 模型训练完成，AUC: {auc:.4f}, 训练时间: {training_time:.2f} 秒")
        
        # 打印结果
        logger.info("\n模型训练结果汇总:")
        for result in results:
            logger.info(f"{result['model']}: AUC = {result['auc']:.4f}, 训练时间 = {result['training_time']:.2f} 秒")
        
        # 保存结果到文件
        import json
        if 'local' in master:
            with open(os.path.join(models_path, "model_results.json"), "w") as f:
                json.dump(results, f, indent=2)
            logger.info("模型训练结果已保存到 models/model_results.json")
        else:
            # 在集群模式下，将结果保存到本地
            with open("model_results.json", "w") as f:
                json.dump(results, f, indent=2)
            logger.info("模型训练结果已保存到本地 model_results.json")
        
        return results
        
    except Exception as e:
        logger.error(f"模型训练失败: {str(e)}")
        import traceback
        traceback.print_exc()
        return []
    finally:
        # 停止Spark会话
        from spark_processing.spark_manager import stop_spark_session
        stop_spark_session()

if __name__ == "__main__":
    logger.info("开始模型训练...")
    results = train_models()
    if results:
        logger.info("模型训练完成！")
    else:
        logger.error("模型训练失败")
