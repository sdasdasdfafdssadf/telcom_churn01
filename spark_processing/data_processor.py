from pyspark.sql import SparkSession, DataFrame
from pyspark.sql.functions import col, when, isnan, count
import logging
import os

from .spark_core.spark_manager import get_spark_session
from .connection_pool import get_pooled_processor, pooled_spark_session
from .spark_config.spark_config import get_spark_config
from .shared_utils import clean_data

logger = logging.getLogger(__name__)

class DataProcessor:
    """
    数据处理器
    
    负责数据的加载、清洗、特征工程和保存
    支持连接池模式，提高连接稳定性
    """
    
    def __init__(self, spark=None, local_mode=False, use_pool=True):
        """
        初始化数据处理器
        
        Args:
            spark: SparkSession实例，如果为None则自动获取
            local_mode: 是否使用本地模式
            use_pool: 是否使用连接池（推荐True）
        """
        self._use_pool = use_pool
        self._spark = spark
        self._pooled_processor = None
        self.config = get_spark_config()
        self.hdfs_config = self.config.get_hdfs_config()
        self.local_mode = local_mode
        
        if use_pool and spark is None:
            self._pooled_processor = get_pooled_processor()
            logger.info("使用连接池模式")
    
    @property
    def spark(self) -> SparkSession:
        """获取SparkSession，支持连接池"""
        if self._spark is not None:
            return self._spark
        
        if self._pooled_processor is not None:
            return self._pooled_processor.get_spark()
        
        # 回退到直接获取
        return get_spark_session(app_name="TelcoChurnDataProcessor")
    
    def release(self):
        """释放连接（仅连接池模式）"""
        if self._pooled_processor is not None:
            self._pooled_processor.release()
            logger.debug("连接已释放")
    
    def __enter__(self):
        """上下文管理器入口"""
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """上下文管理器出口"""
        self.release()
        return False
    
    def load_data(self, file_path: str) -> DataFrame:
        """
        加载数据
        
        Args:
            file_path: 数据文件路径
            
        Returns:
            加载的DataFrame
        """
        logger.info(f"加载数据: {file_path}")
        return self.spark.read.csv(file_path, header=True, inferSchema=True)
    
    def load_data_from_hdfs(self, hdfs_path: str = None) -> DataFrame:
        """
        从HDFS加载数据
        
        Args:
            hdfs_path: HDFS数据路径，如果为None则使用配置中的默认路径
            
        Returns:
            加载的DataFrame
        """
        hdfs_path = hdfs_path or f"{self.hdfs_config['namenode']}{self.hdfs_config['data_path']}/Telco-Customer-Churn.csv"
        logger.info(f"从HDFS加载数据: {hdfs_path}")
        return self.spark.read.csv(hdfs_path, header=True, inferSchema=True)
    
    def clean_data(self, df: DataFrame) -> DataFrame:
        """
        数据清洗
        
        Args:
            df: 原始数据
            
        Returns:
            清洗后的数据
        """
        return clean_data(df)
    
    def feature_engineering(self, df: DataFrame) -> DataFrame:
        """
        特征工程
        
        Args:
            df: 清洗后的数据
            
        Returns:
            特征工程后的数据
        """
        logger.info("开始特征工程")
        # 创建新特征
        df = df.withColumn('TenureGroup', 
                          when(col('tenure') < 12, 'Short')
                          .when(col('tenure') < 36, 'Medium')
                          .otherwise('Long'))
        
        df = df.withColumn('MonthlyChargesGroup',
                          when(col('MonthlyCharges') < 30, 'Low')
                          .when(col('MonthlyCharges') < 60, 'Medium')
                          .otherwise('High'))
        
        logger.info("特征工程完成")
        return df
    
    def save_to_hive(self, df: DataFrame, table_name: str):
        """
        保存到Hive表
        
        Args:
            df: 要保存的数据
            table_name: Hive表名
        """
        logger.info(f"保存数据到Hive表: {table_name}")
        df.write.mode('overwrite').saveAsTable(table_name)
        logger.info(f"数据已保存到Hive表: {table_name}")
    
    def save_to_hdfs(self, df: DataFrame, hdfs_path: str = None):
        """
        保存到HDFS
        
        Args:
            df: 要保存的数据
            hdfs_path: HDFS保存路径，如果为None则使用配置中的默认路径
        """
        hdfs_path = hdfs_path or f"{self.hdfs_config['namenode']}{self.hdfs_config['data_path']}/processed_data"
        logger.info(f"保存数据到HDFS: {hdfs_path}")
        
        try:
            df.write.mode('overwrite').parquet(hdfs_path)
            logger.info(f"数据已保存到HDFS: {hdfs_path}")
        except Exception as e:
            logger.error(f"保存到HDFS失败: {str(e)}")
            # 使用本地存储作为备用方案
            local_path = "data/processed_data"
            logger.info(f"使用本地存储作为备用: {local_path}")
            if not os.path.exists(local_path):
                os.makedirs(local_path)
            df.write.mode('overwrite').parquet(local_path)
            logger.info(f"数据已保存到本地: {local_path}")
    
    def run_etl(self, input_path: str = None, output_path: str = None) -> DataFrame:
        """
        运行完整的ETL流程
        
        Args:
            input_path: 输入数据路径，如果为None则从HDFS加载
            output_path: 输出数据路径，如果为None则使用默认路径
            
        Returns:
            处理后的DataFrame
        """
        logger.info("开始ETL流程")
        
        # 加载数据
        if input_path:
            df = self.load_data(input_path)
        else:
            df = self.load_data_from_hdfs()
        
        # 数据清洗
        df = self.clean_data(df)
        
        # 特征工程
        df = self.feature_engineering(df)
        
        # 保存数据
        if not self.local_mode:
            if output_path:
                self.save_to_hdfs(df, output_path)
            else:
                self.save_to_hdfs(df)
        else:
            logger.info("本地模式：跳过保存步骤")
        
        logger.info("ETL流程完成")
        return df
