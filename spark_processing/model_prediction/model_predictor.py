from pyspark.sql import SparkSession
import logging

from ..spark_core.spark_manager import get_spark_session
from ..spark_config.spark_config import get_spark_config
from ..shared_utils import load_model

logger = logging.getLogger(__name__)

class ModelPredictor:
    def __init__(self):
        # 使用集群模式的SparkSession
        self.spark = get_spark_session(app_name="TelcoChurnPredictor")
        self.config = get_spark_config()
        self.model_config = self.config.get_model_config()
        self.hdfs_config = self.config.get_hdfs_config()
    
    def load_model(self, model_path=None):
        """加载模型"""
        model_path = model_path or self.model_config['local_save_path']
        logger.info(f"开始加载模型: {model_path}")
        
        try:
            model = load_model(model_path)
            logger.info(f"模型已加载: {model_path}")
            return model
        except Exception as e:
            logger.error(f"模型加载失败: {str(e)}")
            raise
    
    def get_data_size(self, df):
        """获取数据大小"""
        try:
            count = df.count()
            logger.info(f"数据量: {count} 条")
            return count
        except Exception as e:
            logger.error(f"获取数据大小失败: {str(e)}")
            return 0
    
    def predict_batch(self, model, df):
        """批量预测"""
        try:
            # 始终使用集群模式预测
            data_size = self.get_data_size(df)
            logger.info(f"数据量: {data_size} 条，使用集群模式预测")
            return self._predict_distributed(model, df)
        except Exception as e:
            logger.error(f"批量预测失败: {str(e)}")
            raise
    
    def _predict_local(self, model, df):
        """本地预测"""
        try:
            logger.info("开始本地批量预测")
            predictions = model.transform(df)
            logger.info("本地批量预测完成")
            return predictions
        except Exception as e:
            logger.error(f"本地预测失败: {str(e)}")
            raise
    
    def _predict_distributed(self, model, df):
        """分布式预测"""
        try:
            logger.info("开始分布式批量预测")
            # 直接使用当前SparkSession进行预测
            predictions = model.transform(df)
            logger.info("分布式批量预测完成")
            return predictions
        except Exception as e:
            logger.error(f"分布式预测失败: {str(e)}")
            raise
    
    def predict_single(self, model, customer_data):
        """单客户预测"""
        try:
            logger.info("开始单客户预测")
            # 创建单行DataFrame
            df = self.spark.createDataFrame([customer_data])
            prediction = model.transform(df)
            result = prediction.first()
            logger.info("单客户预测完成")
            return result
        except Exception as e:
            logger.error(f"单客户预测失败: {str(e)}")
            raise
    
    def get_prediction_probability(self, prediction):
        """获取预测概率"""
        try:
            return prediction['probability'][1]  # 流失的概率
        except Exception as e:
            logger.error(f"获取预测概率失败: {str(e)}")
            raise
    
    def get_prediction_label(self, prediction):
        """获取预测标签"""
        try:
            return 'Churn' if prediction['prediction'] == 1.0 else 'No Churn'
        except Exception as e:
            logger.error(f"获取预测标签失败: {str(e)}")
            raise
    
    def predict_from_hdfs(self, hdfs_path):
        """从HDFS加载数据并进行预测"""
        logger.info(f"从HDFS加载数据: {hdfs_path}")
        df = self.spark.read.parquet(hdfs_path)
        
        # 加载模型
        model = self.load_model()
        
        # 进行预测
        predictions = self.predict_batch(model, df)
        
        return predictions
