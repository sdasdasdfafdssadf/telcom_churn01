#!/usr/bin/env python3
"""
共享工具函数模块

提供通用的工具函数，如数据清洗、文件操作等
"""

import logging
from pyspark.sql import DataFrame
from pyspark.sql.functions import col, when

logger = logging.getLogger(__name__)


def clean_data(df: DataFrame) -> DataFrame:
    """
    数据清洗
    
    Args:
        df: 原始数据
        
    Returns:
        清洗后的数据
    """
    logger.info("开始数据清洗")
    # 处理缺失值
    df = df.na.fill(0, subset=['TotalCharges'])
    
    # 数据类型转换
    df = df.withColumn('TotalCharges', col('TotalCharges').cast('double'))
    
    # 处理分类变量
    categorical_cols = ['gender', 'Partner', 'Dependents', 'PhoneService', 'MultipleLines',
                      'InternetService', 'OnlineSecurity', 'OnlineBackup', 'DeviceProtection',
                      'TechSupport', 'StreamingTV', 'StreamingMovies', 'Contract',
                      'PaperlessBilling', 'PaymentMethod', 'Churn']
    
    for col_name in categorical_cols:
        if col_name in df.columns:
            df = df.withColumn(col_name, col(col_name).cast('string'))
    
    # 处理Churn标签（如果存在）
    if 'Churn' in df.columns:
        df = df.withColumn(
            'label',
            when(col('Churn') == 'Yes', 1.0).otherwise(0.0)
        )
    
    logger.info("数据清洗完成")
    return df


def get_model_config(config, model_type: str) -> dict:
    """
    获取模型配置
    
    Args:
        config: 配置对象
        model_type: 模型类型
        
    Returns:
        模型配置字典
    """
    model_config = config.get_model_config()
    return model_config.get(model_type, model_config.get('default', {}))


def ensure_directory(path: str):
    """
    确保目录存在
    
    Args:
        path: 目录路径
    """
    import os
    if not os.path.exists(path):
        os.makedirs(path)
        logger.info(f"创建目录: {path}")


def save_model(model, path: str):
    """
    保存模型
    
    Args:
        model: 模型对象
        path: 保存路径
    """
    try:
        # 尝试保存最佳模型，而不是整个CrossValidatorModel
        if hasattr(model, 'bestModel'):
            best_model = model.bestModel
            best_model.write().overwrite().save(path)
            logger.info(f"最佳模型已保存到: {path}")
        else:
            model.write().overwrite().save(path)
            logger.info(f"模型已保存到: {path}")
    except Exception as e:
        logger.error(f"模型保存失败: {str(e)}")
        logger.info("模型保存失败，但训练已完成。预测功能将使用内存中的模型。")


def load_model(path: str):
    """
    加载模型
    
    Args:
        path: 模型路径
        
    Returns:
        模型对象
    """
    from pyspark.ml import PipelineModel
    import os
    import pickle
    
    try:
        model = PipelineModel.load(path)
        logger.info(f"模型已加载从: {path}")
        return model
    except Exception as e:
        logger.error(f"模型加载失败: {str(e)}")
        # 尝试使用备用方法
        pickle_path = os.path.join(path, "model.pkl")
        if os.path.exists(pickle_path):
            with open(pickle_path, 'rb') as f:
                model = pickle.load(f)
            logger.info(f"模型已从pickle加载: {pickle_path}")
            return model
        else:
            logger.info("模型加载失败，建议重新训练模型。")
            raise


def df_to_pandas(df):
    """
    将Spark DataFrame转换为Pandas DataFrame
    
    Args:
        df: Spark DataFrame
        
    Returns:
        Pandas DataFrame
    """
    try:
        return df.toPandas()
    except Exception as e:
        logger.error(f"DataFrame转换失败: {str(e)}")
        raise


def pandas_to_df(pdf, spark):
    """
    将Pandas DataFrame转换为Spark DataFrame
    
    Args:
        pdf: Pandas DataFrame
        spark: SparkSession
        
    Returns:
        Spark DataFrame
    """
    try:
        return spark.createDataFrame(pdf)
    except Exception as e:
        logger.error(f"Pandas转换失败: {str(e)}")
        raise
