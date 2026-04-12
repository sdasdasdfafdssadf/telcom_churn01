#!/usr/bin/env python3
"""
SparkSession管理模块
实现单例模式管理SparkSession，避免重复创建和资源冲突
"""

import logging
from typing import Optional, Dict, Any
from contextlib import contextmanager

from pyspark.sql import SparkSession

from ..spark_config.spark_config import get_spark_config


logger = logging.getLogger(__name__)


class SparkManager:
    """
    SparkSession管理器（单例模式）
    
    统一管理SparkSession的创建、配置和销毁
    避免多个组件重复创建Session导致的资源冲突
    """
    
    _instance = None
    _spark = None
    _config = None
    _app_count = 0
    _max_retries = 3
    _retry_delay = 1.0
    
    def __new__(cls):
        """单例模式实现"""
        if cls._instance is None:
            cls._instance = super(SparkManager, cls).__new__(cls)
        return cls._instance
    
    @classmethod
    def _check_spark_active(cls) -> bool:
        """检查SparkSession是否真正活跃"""
        if cls._spark is None:
            return False
        try:
            # 尝试访问SparkContext
            sc = cls._spark.sparkContext
            # 尝试简单操作验证
            cls._spark.range(1).count()
            return True
        except Exception as e:
            logger.warning(f"SparkSession健康检查失败: {e}")
            return False
    
    @classmethod
    def get_session(cls, app_name: Optional[str] = None, 
                   configs: Optional[Dict[str, Any]] = None) -> SparkSession:
        """
        获取SparkSession实例，支持自动重连

        如果Session不存在或已停止，则创建新Session
        自动检测不健康的Session并重新创建

        Args:
            app_name: 应用名称
            configs: 额外的Spark配置

        Returns:
            SparkSession实例
        """
        # 检查现有Session是否活跃
        if cls._spark is not None:
            if cls._check_spark_active():
                logger.debug("复用现有的活跃SparkSession")
                return cls._spark
            else:
                logger.warning("现有SparkSession不活跃，将重新创建")
                try:
                    cls._spark.stop()
                except Exception as e:
                    logger.warning(f"停止SparkSession时出错: {e}")
                finally:
                    cls._spark = None
        
        # 尝试创建新Session，带重试机制
        for attempt in range(cls._max_retries):
            try:
                # 尝试获取或创建SparkSession
                cls._spark = cls._create_session(app_name, configs)
                cls._app_count += 1
                logger.info(f"创建新的SparkSession成功，尝试次数: {attempt + 1}，当前应用数: {cls._app_count}")
                return cls._spark
            except Exception as e:
                logger.error(f"创建SparkSession失败 (尝试 {attempt + 1}/{cls._max_retries}): {e}")
                
                # 特别处理SparkContext已存在的错误
                if "Only one SparkContext should be running" in str(e):
                    logger.warning("检测到SparkContext冲突，尝试清理环境")
                    # 尝试强制停止所有Spark相关进程
                    try:
                        # 导入必要的模块
                        from pyspark.context import SparkContext
                        # 尝试获取并停止现有的SparkContext
                        if SparkContext._active_spark_context:
                            logger.info("停止现有的SparkContext")
                            SparkContext._active_spark_context.stop()
                    except Exception as stop_error:
                        logger.warning(f"清理SparkContext时出错: {stop_error}")
                
                if attempt < cls._max_retries - 1:
                    import time
                    time.sleep(cls._retry_delay * (attempt + 1))
                    continue
                else:
                    logger.error("所有重试都失败")
                    raise
    
    @classmethod
    def _create_session(cls, app_name: Optional[str] = None,
                       configs: Optional[Dict[str, Any]] = None) -> SparkSession:
        """
        创建新的SparkSession
        
        Args:
            app_name: 应用名称
            configs: 额外的Spark配置
            
        Returns:
            SparkSession实例
        """
        # 获取配置
        spark_config = get_spark_config()
        
        # 使用传入的app_name或配置中的默认名称
        app_name = app_name or spark_config.get_app_name()
        
        logger.info(f"正在创建SparkSession: {app_name}")
        
        # 构建SparkSession
        builder = SparkSession.builder.appName(app_name)
        
        # 设置Master
        master = spark_config.get_master()
        builder = builder.master(master)
        logger.info(f"Spark Master: {master}")
        
        # 应用配置
        spark_configs = spark_config.get_spark_configs()
        for key, value in spark_configs.items():
            builder = builder.config(key, value)
            logger.debug(f"Spark配置: {key}={value}")
        
        # 优化连接和资源配置
        builder = builder.config("spark.network.timeout", "120s")
        builder = builder.config("spark.executor.heartbeatInterval", "30s")
        builder = builder.config("spark.driver.maxResultSize", "2g")
        builder = builder.config("spark.rpc.askTimeout", "60s")
        builder = builder.config("spark.scheduler.mode", "FAIR")
        
        # 应用额外配置
        if configs:
            for key, value in configs.items():
                builder = builder.config(key, value)
                logger.debug(f"额外配置: {key}={value}")
        
        # 启用Hive支持（如果配置中启用）
        if spark_config.is_hive_enabled():
            builder = builder.enableHiveSupport()
            logger.info("已启用Hive支持")
        
        # 创建Session
        spark = builder.getOrCreate()
        
        logger.info(f"SparkSession创建成功: {app_name}")
        logger.info(f"Spark版本: {spark.version}")
        logger.info(f"Spark UI: {spark.sparkContext.uiWebUrl}")
        
        return spark
    
    @classmethod
    def stop_session(cls):
        """停止当前SparkSession"""
        if cls._spark is not None:
            try:
                cls._spark.stop()
                logger.info("SparkSession已停止")
            except Exception as e:
                logger.error(f"停止SparkSession时出错: {e}")
            finally:
                cls._spark = None
                cls._app_count = max(0, cls._app_count - 1)
    
    @classmethod
    def is_active(cls) -> bool:
        """检查SparkSession是否活跃"""
        return cls._check_spark_active()
    
    @classmethod
    def get_health_status(cls) -> dict:
        """获取Spark健康状态"""
        status = {
            'is_active': False,
            'app_count': cls._app_count,
            'spark_version': None,
            'ui_url': None,
            'error': None
        }
        
        if cls._spark is not None:
            try:
                if cls._check_spark_active():
                    status['is_active'] = True
                    status['spark_version'] = cls._spark.version
                    status['ui_url'] = cls._spark.sparkContext.uiWebUrl
                else:
                    status['error'] = 'SparkSession不健康'
            except Exception as e:
                status['error'] = str(e)
        else:
            status['error'] = 'SparkSession未创建'
        
        return status
    
    @classmethod
    def get_app_count(cls) -> int:
        """获取当前活跃的应用数量"""
        return cls._app_count


@contextmanager
def spark_session_context(app_name: Optional[str] = None,
                         configs: Optional[Dict[str, Any]] = None):
    """
    SparkSession上下文管理器
    
    使用示例:
    ```python
    with spark_session_context("MyApp") as spark:
        df = spark.read.csv("data.csv")
        df.show()
    # Session会自动停止
    ```
    
    Args:
        app_name: 应用名称
        configs: 额外的Spark配置
        
    Yields:
        SparkSession实例
    """
    spark = None
    try:
        spark = SparkManager.get_session(app_name, configs)
        yield spark
    finally:
        # 注意：这里不自动停止Session，因为可能还有其他组件在使用
        # 如果需要停止，可以显式调用 SparkManager.stop_session()
        pass


class SparkResourceManager:
    """
    Spark资源管理器
    
    用于管理Spark资源的生命周期，支持上下文管理器模式
    """
    
    def __init__(self, app_name: Optional[str] = None,
                 configs: Optional[Dict[str, Any]] = None,
                 auto_stop: bool = False):
        """
        初始化资源管理器
        
        Args:
            app_name: 应用名称
            configs: 额外的Spark配置
            auto_stop: 是否在退出时自动停止Session
        """
        self.app_name = app_name
        self.configs = configs
        self.auto_stop = auto_stop
        self.spark = None
    
    def __enter__(self):
        """进入上下文"""
        self.spark = SparkManager.get_session(self.app_name, self.configs)
        return self.spark
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """退出上下文"""
        if self.auto_stop:
            SparkManager.stop_session()
        
        # 记录异常
        if exc_type is not None:
            logger.error(f"Spark操作异常: {exc_type.__name__}: {exc_val}")
        
        return False  # 不抑制异常


def get_spark_session(app_name: Optional[str] = None,
                     configs: Optional[Dict[str, Any]] = None) -> SparkSession:
    """
    便捷函数：获取SparkSession
    
    Args:
        app_name: 应用名称
        configs: 额外的Spark配置
        
    Returns:
        SparkSession实例
    """
    return SparkManager.get_session(app_name, configs)


def stop_spark_session():
    """便捷函数：停止SparkSession"""
    SparkManager.stop_session()


def is_spark_active() -> bool:
    """便捷函数：检查SparkSession是否活跃"""
    return SparkManager.is_active()


def reset_spark_config():
    """重置Spark配置，停止现有Session"""
    SparkManager.stop_session()
    logger.info("Spark配置已重置，现有Session已停止")
