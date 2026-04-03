#!/usr/bin/env python3
"""
Spark处理模块

提供Spark相关的数据处理、模型训练、预测等功能
"""

# 配置管理
from .spark_config import SparkConfig, get_spark_config, reset_spark_config

# SparkSession管理
from .spark_manager import (
    SparkManager, SparkResourceManager,
    get_spark_session, stop_spark_session, is_spark_active,
    spark_session_context
)

# 工具函数
from .shared_utils import clean_data, get_model_config, ensure_directory

# 特征工程
from .feature_pipeline import FeatureEngineeringPipeline, FeatureTransformer

# 核心模块
from .data_processor import DataProcessor
from .model_trainer import ModelTrainer
from .model_predictor import ModelPredictor
from .real_time_processor import RealTimeProcessor
from .scenario_simulator import ScenarioSimulator
from .explainability import ExplainabilityAnalyzer

__all__ = [
    # 配置管理
    'SparkConfig',
    'get_spark_config',
    'reset_spark_config',
    
    # SparkSession管理
    'SparkManager',
    'SparkResourceManager',
    'get_spark_session',
    'stop_spark_session',
    'is_spark_active',
    'spark_session_context',
    
    # 工具函数
    'clean_data',
    'get_model_config',
    'ensure_directory',
    
    # 特征工程
    'FeatureEngineeringPipeline',
    'FeatureTransformer',
    
    # 核心模块
    'DataProcessor',
    'ModelTrainer',
    'ModelPredictor',
    'RealTimeProcessor',
    'ScenarioSimulator',
    'ExplainabilityAnalyzer',
]

__version__ = '1.0.0'
