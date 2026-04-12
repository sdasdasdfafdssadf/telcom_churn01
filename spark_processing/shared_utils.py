#!/usr/bin/env python3
"""
共享工具函数模块

提供通用的工具函数，如数据清洗、文件操作等
"""

import logging
import json
from datetime import datetime
from pyspark.sql import DataFrame
from pyspark.sql.functions import col, when
import os
import pickle
from pyspark.ml import PipelineModel, Pipeline
from pyspark.ml.classification import RandomForestClassificationModel, LogisticRegressionModel, LinearSVCModel
import json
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
    
    
    # 确保目录存在
    ensure_directory(path)
    
    try:
        # 尝试保存最佳模型，而不是整个CrossValidatorModel
        if hasattr(model, 'bestModel'):
            best_model = model.bestModel
            best_model.write().overwrite().save(path)
            logger.info(f"最佳模型已保存到: {path}")
        else:
            model.write().overwrite().save(path)
            logger.info(f"模型已保存到: {path}")
        
        # 同时保存模型元数据
        metadata = {
            'model_type': type(model).__name__,
            'save_time': datetime.now().isoformat(),
            'version': '1.0'
        }
        metadata_path = os.path.join(path, "metadata.json")
        with open(metadata_path, 'w') as f:
            json.dump(metadata, f, indent=2)
        logger.info(f"模型元数据已保存到: {metadata_path}")
        
    except Exception as e:
        logger.error(f"模型保存失败: {str(e)}")
        # 尝试使用pickle保存作为备用
        try:
            pickle_path = os.path.join(path, "model.pkl")
            with open(pickle_path, 'wb') as f:
                pickle.dump(model, f)
            logger.info(f"模型已保存为pickle格式: {pickle_path}")
        except Exception as pickle_e:
            logger.error(f"Pickle保存也失败: {str(pickle_e)}")
            logger.info("模型保存失败，但训练已完成。预测功能将使用内存中的模型。")


def load_model(path: str):
    """
    加载模型
    
    Args:
        path: 模型路径
        
    Returns:
        模型对象
    """
    
    # 检查路径是否存在
    if not os.path.exists(path):
        logger.error(f"模型路径不存在: {path}")
        raise FileNotFoundError(f"模型路径不存在: {path}")
    
    # 尝试多种加载方法
    load_methods = [
        # 方法1: 尝试加载为PipelineModel
        lambda: PipelineModel.load(path),
        # 方法2: 尝试加载为具体的模型类型
        lambda: RandomForestClassificationModel.load(path),
        lambda: LogisticRegressionModel.load(path),
        lambda: LinearSVCModel.load(path),
        # 方法3: 尝试从pickle加载
        lambda: pickle.load(open(os.path.join(path, "model.pkl"), 'rb')) if os.path.exists(os.path.join(path, "model.pkl")) else None
    ]
    
    for i, load_method in enumerate(load_methods):
        try:
            model = load_method()
            if model is not None:
                logger.info(f"模型已加载从: {path}")
                # 加载元数据
                metadata_path = os.path.join(path, "metadata.json")
                if os.path.exists(metadata_path):
                    with open(metadata_path, 'r') as f:
                        metadata = json.load(f)
                    logger.info(f"模型元数据: {metadata}")
                return model
        except Exception as e:
            logger.debug(f"加载方法 {i+1} 失败: {str(e)}")
    
    # 所有方法都失败
    logger.error("所有模型加载方法都失败")
    logger.info("模型加载失败，建议重新训练模型。")
    raise Exception("无法加载模型，请检查模型路径和格式")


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
