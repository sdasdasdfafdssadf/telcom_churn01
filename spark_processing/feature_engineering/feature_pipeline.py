#!/usr/bin/env python3
"""
统一的特征工程Pipeline
确保训练和预测使用相同的特征处理逻辑
"""

import logging
from typing import List, Optional
import pickle
import os

from pyspark.sql import DataFrame, SparkSession
from pyspark.sql.functions import col, when, lit, udf
from pyspark.sql.types import DoubleType, StringType
from pyspark.ml import Pipeline, PipelineModel
from pyspark.ml.feature import (
    StringIndexer, OneHotEncoder, VectorAssembler,
    StandardScaler, Imputer, Bucketizer
)

from ..spark_core.spark_manager import get_spark_session


logger = logging.getLogger(__name__)


class FeatureEngineeringPipeline:
    """
    统一的特征工程Pipeline
    
    确保训练和预测使用相同的特征转换逻辑
    支持保存和加载Pipeline，避免训练/预测不一致
    """
    
    # 数值型特征
    NUMERIC_FEATURES = [
        'tenure', 'MonthlyCharges', 'TotalCharges'
    ]
    
    # 类别型特征
    CATEGORICAL_FEATURES = [
        'gender', 'SeniorCitizen', 'Partner', 'Dependents',
        'PhoneService', 'MultipleLines', 'InternetService',
        'OnlineSecurity', 'OnlineBackup', 'DeviceProtection',
        'TechSupport', 'StreamingTV', 'StreamingMovies',
        'Contract', 'PaperlessBilling', 'PaymentMethod'
    ]
    
    # 二元特征（是/否）
    BINARY_FEATURES = [
        'gender', 'SeniorCitizen', 'Partner', 'Dependents',
        'PhoneService', 'PaperlessBilling'
    ]
    
    # 服务特征（包含No internet service等）
    SERVICE_FEATURES = [
        'MultipleLines', 'OnlineSecurity', 'OnlineBackup',
        'DeviceProtection', 'TechSupport', 'StreamingTV', 'StreamingMovies'
    ]
    
    def __init__(self, spark: Optional[SparkSession] = None):
        """
        初始化特征工程Pipeline
        
        Args:
            spark: SparkSession实例，如果为None则自动获取
        """
        self.spark = spark or get_spark_session(app_name="TelcoChurnFeatureEngineering")
        self.pipeline: Optional[Pipeline] = None
        self.pipeline_model: Optional[PipelineModel] = None
        self.feature_cols: List[str] = []
        
    def create_pipeline(self, handle_invalid: str = "keep") -> Pipeline:
        """
        创建特征工程Pipeline
        
        Args:
            handle_invalid: 处理无效值的方式
            
        Returns:
            Pipeline实例
        """
        stages = []
        
        # 1. 数据清洗和转换
        logger.info("创建数据清洗阶段")
        
        # 2. 处理TotalCharges列（可能包含空格）
        # 注意：这里使用UDF在transform中处理，不在Pipeline中
        
        # 3. 创建Tenure分组
        tenure_splits = [0, 12, 24, 48, float('inf')]
        tenure_bucketizer = Bucketizer(
            splits=tenure_splits,
            inputCol="tenure",
            outputCol="tenure_group",
            handleInvalid="keep"
        )
        stages.append(tenure_bucketizer)
        
        # 4. 创建MonthlyCharges分组
        charges_splits = [0, 35, 65, 100, float('inf')]
        charges_bucketizer = Bucketizer(
            splits=charges_splits,
            inputCol="MonthlyCharges",
            outputCol="monthly_charges_group",
            handleInvalid="keep"
        )
        stages.append(charges_bucketizer)
        
        # 5. 对类别特征进行编码
        logger.info("创建类别特征编码阶段")
        indexed_cols = []
        encoded_cols = []
        
        for col_name in self.CATEGORICAL_FEATURES:
            # StringIndexer
            indexer = StringIndexer(
                inputCol=col_name,
                outputCol=f"{col_name}_indexed",
                handleInvalid=handle_invalid
            )
            stages.append(indexer)
            indexed_cols.append(f"{col_name}_indexed")
            
            # OneHotEncoder
            encoder = OneHotEncoder(
                inputCol=f"{col_name}_indexed",
                outputCol=f"{col_name}_encoded",
                dropLast=False
            )
            stages.append(encoder)
            encoded_cols.append(f"{col_name}_encoded")
        
        # 6. 处理数值特征
        logger.info("创建数值特征处理阶段")
        
        # 对TotalCharges进行填充
        total_charges_imputer = Imputer(
            inputCols=["TotalCharges"],
            outputCols=["TotalCharges_imputed"],
            strategy="median"
        )
        stages.append(total_charges_imputer)
        
        # 7. 特征组合
        # 基础数值特征
        numeric_assembler = VectorAssembler(
            inputCols=["tenure", "MonthlyCharges", "TotalCharges_imputed"],
            outputCol="numeric_features",
            handleInvalid="keep"
        )
        stages.append(numeric_assembler)
        
        # 标准化数值特征
        numeric_scaler = StandardScaler(
            inputCol="numeric_features",
            outputCol="numeric_features_scaled",
            withStd=True,
            withMean=True
        )
        stages.append(numeric_scaler)
        
        # 8. 最终特征组合
        final_feature_cols = ["numeric_features_scaled"] + encoded_cols + \
                           ["tenure_group", "monthly_charges_group"]
        
        final_assembler = VectorAssembler(
            inputCols=final_feature_cols,
            outputCol="features",
            handleInvalid="keep"
        )
        stages.append(final_assembler)
        
        self.feature_cols = final_feature_cols
        
        logger.info(f"Pipeline创建完成，共{len(stages)}个阶段")
        
        return Pipeline(stages=stages)
    
    def fit(self, df: DataFrame) -> 'FeatureEngineeringPipeline':
        """
        拟合Pipeline
        
        Args:
            df: 训练数据
            
        Returns:
            self
        """
        logger.info("开始拟合特征工程Pipeline")
        
        # 创建Pipeline
        self.pipeline = self.create_pipeline()
        
        # 数据预处理
        df_processed = self._preprocess_data(df)
        
        # 拟合Pipeline
        self.pipeline_model = self.pipeline.fit(df_processed)
        
        logger.info("特征工程Pipeline拟合完成")
        
        return self
    
    def transform(self, df: DataFrame) -> DataFrame:
        """
        转换数据
        
        Args:
            df: 输入数据
            
        Returns:
            转换后的数据
        """
        if self.pipeline_model is None:
            raise ValueError("Pipeline未拟合，请先调用fit()")
        
        logger.info("开始转换数据")
        
        # 数据预处理
        df_processed = self._preprocess_data(df)
        
        # 应用Pipeline
        df_transformed = self.pipeline_model.transform(df_processed)
        
        logger.info("数据转换完成")
        
        return df_transformed
    
    def _preprocess_data(self, df: DataFrame) -> DataFrame:
        """
        数据预处理
        
        Args:
            df: 原始数据
            
        Returns:
            预处理后的数据
        """
        logger.info("开始数据预处理")
        
        # 1. 处理TotalCharges列（可能包含空格）
        if 'TotalCharges' in df.columns:
            # 将空格转换为null
            df = df.withColumn(
                'TotalCharges',
                when(col('TotalCharges') == ' ', None)
                .otherwise(col('TotalCharges'))
            )
            # 转换为double类型
            df = df.withColumn('TotalCharges', col('TotalCharges').cast('double'))
        
        # 2. 处理Churn标签（如果存在）
        if 'Churn' in df.columns:
            df = df.withColumn(
                'label',
                when(col('Churn') == 'Yes', 1.0).otherwise(0.0)
            )
        
        # 3. 确保数值列为正确的类型
        for col_name in self.NUMERIC_FEATURES:
            if col_name in df.columns:
                df = df.withColumn(col_name, col(col_name).cast('double'))
        
        logger.info("数据预处理完成")
        
        return df
    
    def save(self, path: str):
        """
        保存Pipeline模型
        
        Args:
            path: 保存路径
        """
        if self.pipeline_model is None:
            raise ValueError("Pipeline未拟合，无法保存")
        
        logger.info(f"保存Pipeline模型到: {path}")
        
        # 保存Spark Pipeline模型
        self.pipeline_model.write().overwrite().save(path)
        
        # 保存特征列信息
        metadata = {
            'feature_cols': self.feature_cols,
            'numeric_features': self.NUMERIC_FEATURES,
            'categorical_features': self.CATEGORICAL_FEATURES
        }
        
        metadata_path = os.path.join(path, 'metadata.pkl')
        with open(metadata_path, 'wb') as f:
            pickle.dump(metadata, f)
        
        logger.info("Pipeline模型保存完成")
    
    def load(self, path: str) -> 'FeatureEngineeringPipeline':
        """
        加载Pipeline模型
        
        Args:
            path: 模型路径
            
        Returns:
            self
        """
        logger.info(f"从{path}加载Pipeline模型")
        
        # 加载Spark Pipeline模型
        self.pipeline_model = PipelineModel.load(path)
        
        # 加载元数据
        metadata_path = os.path.join(path, 'metadata.pkl')
        if os.path.exists(metadata_path):
            with open(metadata_path, 'rb') as f:
                metadata = pickle.load(f)
                self.feature_cols = metadata.get('feature_cols', [])
        
        logger.info("Pipeline模型加载完成")
        
        return self
    
    def get_feature_importance(self, model) -> dict:
        """
        获取特征重要性
        
        Args:
            model: 训练好的模型
            
        Returns:
            特征重要性字典
        """
        # 这里需要根据具体模型类型实现
        # 例如RandomForestModel有featureImportances属性
        try:
            importances = model.featureImportances.toArray()
            return dict(zip(self.feature_cols, importances))
        except:
            logger.warning("无法获取特征重要性")
            return {}


class FeatureTransformer:
    """
    特征转换器
    
    用于实时预测时的特征转换
    """
    
    def __init__(self, spark: Optional[SparkSession] = None):
        self.spark = spark or get_spark_session(app_name="TelcoChurnFeatureTransformer")
        self.pipeline = FeatureEngineeringPipeline(self.spark)
    
    def transform_single(self, data: dict) -> dict:
        """
        转换单条数据
        
        Args:
            data: 原始数据字典
            
        Returns:
            转换后的特征向量
        """
        # 创建DataFrame
        df = self.spark.createDataFrame([data])
        
        # 应用预处理
        df_processed = self.pipeline._preprocess_data(df)
        
        # 这里简化处理，实际应该使用PipelineModel
        # 返回特征向量
        return {
            'features': df_processed.collect()[0].asDict()
        }
    
    def transform_batch(self, data_list: List[dict]) -> DataFrame:
        """
        转换批量数据
        
        Args:
            data_list: 数据列表
            
        Returns:
            转换后的DataFrame
        """
        # 创建DataFrame
        df = self.spark.createDataFrame(data_list)
        
        # 应用预处理
        df_processed = self.pipeline._preprocess_data(df)
        
        return df_processed
