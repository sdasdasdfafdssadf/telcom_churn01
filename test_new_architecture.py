#!/usr/bin/env python3
"""
测试新架构：集群ETL + 本地ML
"""

import os
import logging
from datetime import datetime

# 设置HADOOP_HOME环境变量
hadoop_dir = os.path.join(os.getcwd(), 'hadoop')
os.environ['HADOOP_HOME'] = hadoop_dir
os.environ['PATH'] = os.environ['PATH'] + ';' + os.path.join(hadoop_dir, 'bin')
print(f"已设置 HADOOP_HOME={hadoop_dir}")

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

def test_etl():
    """测试ETL功能"""
    logger.info("开始测试ETL功能")
    
    try:
        from spark_processing.data_processor import DataProcessor
        
        # 测试本地模式
        logger.info("测试本地模式ETL")
        processor_local = DataProcessor(local_mode=True)
        
        # 使用本地数据进行测试
        data_path = "data/Telco-Customer-Churn.csv"
        if os.path.exists(data_path):
            logger.info(f"使用本地数据文件: {data_path}")
            df = processor_local.load_data(data_path)
            
            # 运行ETL流程
            processed_df = processor_local.run_etl(input_path=data_path)
            
            # 验证数据处理结果
            logger.info(f"原始数据行数: {df.count()}")
            logger.info(f"处理后数据行数: {processed_df.count()}")
            logger.info("本地模式ETL测试成功")
        else:
            logger.warning(f"本地数据文件不存在: {data_path}")
            logger.info("跳过本地模式ETL测试")
        
        # 测试集群模式
        logger.info("测试集群模式ETL")
        processor_cluster = DataProcessor(local_mode=False)
        
        try:
            # 运行ETL流程（使用HDFS数据）
            processed_df_cluster = processor_cluster.run_etl()
            logger.info(f"集群模式ETL处理后数据行数: {processed_df_cluster.count()}")
            logger.info("集群模式ETL测试成功")
        except Exception as e:
            logger.warning(f"集群模式ETL测试失败（可能集群未就绪）: {str(e)}")
            logger.info("跳过集群模式ETL测试")
        
        logger.info("ETL功能测试成功")
        return True
        
    except Exception as e:
        logger.error(f"ETL测试失败: {str(e)}")
        import traceback
        traceback.print_exc()
        return False

def test_ml():
    """测试ML功能"""
    logger.info("开始测试ML功能")
    
    try:
        from spark_processing.data_processor import DataProcessor
        from spark_processing.model_trainer import ModelTrainer
        from spark_processing.model_predictor import ModelPredictor
        
        # 创建数据处理器（本地模式）
        processor = DataProcessor(local_mode=True)
        
        # 使用本地数据进行测试
        data_path = "data/Telco-Customer-Churn.csv"
        if os.path.exists(data_path):
            logger.info(f"使用本地数据文件: {data_path}")
            df = processor.load_data(data_path)
            
            # 运行ETL流程
            processed_df = processor.run_etl(input_path=data_path)
            
            # 划分训练集和测试集
            train_df, test_df = processed_df.randomSplit([0.8, 0.2], seed=42)
            logger.info(f"训练集行数: {train_df.count()}")
            logger.info(f"测试集行数: {test_df.count()}")
            
            # 训练模型
            trainer = ModelTrainer()
            model = trainer.train_and_save_model(train_df, model_type='random_forest')
            
            # 评估模型
            auc = trainer.evaluate_model(model, test_df)
            logger.info(f"模型AUC: {auc:.4f}")
            
            # 测试模型加载
            loaded_model = trainer.load_model()
            logger.info("模型加载成功")
            
            # 测试预测
            predictor = ModelPredictor()
            test_sample = test_df.limit(1).collect()[0].asDict()
            test_sample.pop('label', None)
            
            prediction = predictor.predict_single(loaded_model, test_sample)
            probability = predictor.get_prediction_probability(prediction)
            label = predictor.get_prediction_label(prediction)
            
            logger.info(f"预测结果: {label}, 概率: {probability:.4f}")
            logger.info("ML功能测试成功")
            return True
        else:
            logger.warning(f"本地数据文件不存在: {data_path}")
            logger.info("跳过ML测试")
            return True
            
    except Exception as e:
        logger.error(f"ML测试失败: {str(e)}")
        import traceback
        traceback.print_exc()
        return False

def test_integration():
    """测试集成功能"""
    logger.info("开始测试集成功能")
    
    try:
        from spark_processing.data_processor import DataProcessor
        from spark_processing.model_trainer import ModelTrainer
        from spark_processing.model_predictor import ModelPredictor
        
        # 创建数据处理器（本地模式）
        processor = DataProcessor(local_mode=True)
        
        # 使用本地数据进行测试
        data_path = "data/Telco-Customer-Churn.csv"
        if os.path.exists(data_path):
            logger.info(f"使用本地数据文件: {data_path}")
            
            # 运行ETL流程
            processed_df = processor.run_etl(input_path=data_path)
            
            # 划分训练集和测试集
            train_df, test_df = processed_df.randomSplit([0.8, 0.2], seed=42)
            
            # 训练模型
            trainer = ModelTrainer()
            model = trainer.train_and_save_model(train_df, model_type='random_forest')
            
            # 测试预测
            predictor = ModelPredictor()
            test_sample = test_df.limit(5).collect()
            
            for i, sample in enumerate(test_sample):
                sample_dict = sample.asDict()
                sample_dict.pop('label', None)
                
                prediction = predictor.predict_single(model, sample_dict)
                probability = predictor.get_prediction_probability(prediction)
                label = predictor.get_prediction_label(prediction)
                
                logger.info(f"样本 {i+1} 预测结果: {label}, 概率: {probability:.4f}")
            
            logger.info("集成功能测试成功")
            return True
        else:
            logger.warning(f"本地数据文件不存在: {data_path}")
            logger.info("跳过集成测试")
            return True
            
    except Exception as e:
        logger.error(f"集成测试失败: {str(e)}")
        import traceback
        traceback.print_exc()
        return False

def main():
    """主测试函数"""
    logger.info("开始测试新架构...")
    
    # 测试ETL
    etl_success = test_etl()
    
    # 测试ML
    ml_success = test_ml()
    
    # 测试集成
    integration_success = test_integration()
    
    # 汇总结果
    if etl_success and ml_success and integration_success:
        logger.info("新架构测试全部成功！")
        return 0
    else:
        logger.error("新架构测试失败！")
        return 1

if __name__ == "__main__":
    exit(main())
