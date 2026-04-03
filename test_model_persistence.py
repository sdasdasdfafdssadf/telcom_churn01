#!/usr/bin/env python3
"""
测试模型持久化功能
训练模型并保存，然后加载并测试预测功能
"""

import os
import logging
from datetime import datetime

# 设置HADOOP_HOME环境变量
hadoop_dir = os.path.join(os.getcwd(), 'hadoop')
os.environ['HADOOP_HOME'] = hadoop_dir
print(f"已设置 HADOOP_HOME={hadoop_dir}")

from pyspark.sql import SparkSession
from pyspark.ml import Pipeline
from pyspark.ml.feature import (
    StringIndexer, OneHotEncoder, VectorAssembler,
    StandardScaler, Imputer, Bucketizer
)
from pyspark.ml.classification import (
    RandomForestClassifier,
    LogisticRegression,
    GBTClassifier
)
from pyspark.ml.evaluation import BinaryClassificationEvaluator

from spark_processing.spark_manager import get_spark_session, stop_spark_session
from spark_processing.model_trainer import ModelTrainer
from spark_processing.model_predictor import ModelPredictor

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

def test_model_persistence():
    """
    测试模型持久化功能
    """
    try:
        # 设置HADOOP_HOME环境变量
        import os
        hadoop_dir = os.path.join(os.getcwd(), 'hadoop')
        os.environ['HADOOP_HOME'] = hadoop_dir
        os.environ['PATH'] = os.environ['PATH'] + ';' + os.path.join(hadoop_dir, 'bin')
        print(f"已设置 HADOOP_HOME={hadoop_dir}")
        
        # 初始化模型训练器
        logger.info("初始化模型训练器")
        trainer = ModelTrainer()
        
        # 读取数据
        data_path = "data/Telco-Customer-Churn.csv"
        logger.info(f"正在读取数据: {data_path}")
        df = trainer.spark.read.csv(data_path, header=True, inferSchema=True)
        logger.info(f"数据读取成功，共 {df.count()} 条记录")
        
        # 训练并保存模型
        logger.info("开始训练并保存模型")
        start_time = datetime.now()
        model = trainer.train_and_save_model(df, model_type='random_forest')
        training_time = (datetime.now() - start_time).total_seconds()
        logger.info(f"模型训练和保存完成，耗时: {training_time:.2f} 秒")
        
        # 测试预测功能
        logger.info("测试预测功能")
        predictor = ModelPredictor()
        
        # 从数据中取一条数据进行预测
        test_sample = df.limit(1).collect()[0].asDict()
        
        # 数据清洗：将TotalCharges转换为数值类型
        test_sample['TotalCharges'] = float(test_sample['TotalCharges']) if test_sample['TotalCharges'] else 0.0
        
        prediction = predictor.predict_single(model, test_sample)
        probability = predictor.get_prediction_probability(prediction)
        label = predictor.get_prediction_label(prediction)
        
        logger.info(f"预测结果: {label}, 概率: {probability:.4f}")
        logger.info("预测功能测试成功")
        
        # 测试批量预测
        logger.info("测试批量预测")
        batch_predictions = predictor.predict_batch(model, df.limit(10))
        batch_count = batch_predictions.count()
        logger.info(f"批量预测完成，共 {batch_count} 条结果")
        
        return True
        
    except Exception as e:
        logger.error(f"测试失败: {str(e)}")
        import traceback
        traceback.print_exc()
        return False
    finally:
        # 停止Spark会话
        stop_spark_session()

if __name__ == "__main__":
    logger.info("开始测试模型持久化功能...")
    success = test_model_persistence()
    if success:
        logger.info("模型持久化测试成功！")
    else:
        logger.error("模型持久化测试失败！")
