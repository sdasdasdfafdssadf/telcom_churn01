# Spark处理模块

# 从子模块导入核心功能
from .spark_config.spark_config import SparkConfig, get_spark_config, reset_spark_config
from .spark_core.spark_manager import SparkManager, get_spark_session, stop_spark_session, is_spark_active, reset_spark_config as reset_spark_core_config, SparkResourceManager
from .model_training.model_trainer import ModelTrainer
from .model_prediction.model_predictor import ModelPredictor
from .feature_engineering.feature_pipeline import FeatureEngineeringPipeline
from .hdfs_utils.hdfs_operations import HDFSOperations, check_hdfs_availability, get_hdfs_file_size
from .explainability.explainability import ModelExplainer

# 版本信息
__version__ = "1.0.0"

# 导出的主要类和函数
__all__ = [
    # 配置
    "SparkConfig",
    "get_spark_config",
    "reset_spark_config",
    
    # Spark核心
    "SparkManager",
    "SparkResourceManager",
    "get_spark_session",
    "stop_spark_session",
    "is_spark_active",
    
    # 模型训练
    "ModelTrainer",
    
    # 模型预测
    "ModelPredictor",
    
    # 特征工程
    "FeatureEngineeringPipeline",
    
    # HDFS工具
    "HDFSOperations",
    "check_hdfs_availability",
    "get_hdfs_file_size",
    
    # 模型解释
    "ModelExplainer"
]
