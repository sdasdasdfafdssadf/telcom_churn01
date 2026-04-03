#!/usr/bin/env python3
"""
Spark连接池管理模块

实现连接池管理，支持连接复用、健康检查和自动恢复
"""

import logging
import threading
import time
from typing import Optional, Dict, Any, Callable
from queue import Queue, Empty
from contextlib import contextmanager

from pyspark.sql import SparkSession
from .spark_manager import SparkManager

logger = logging.getLogger(__name__)


class SparkConnectionPool:
    """
    Spark连接池
    
    管理多个Spark连接，支持连接复用和健康检查
    """
    
    _instance = None
    _lock = threading.Lock()
    
    def __new__(cls):
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super(SparkConnectionPool, cls).__new__(cls)
                    cls._instance._initialized = False
        return cls._instance
    
    def __init__(self, pool_size: int = 1, max_retries: int = 3):
        """
        初始化连接池
        
        Args:
            pool_size: 连接池大小（Spark通常只需要1个连接）
            max_retries: 最大重试次数
        """
        if self._initialized:
            return
            
        self._pool_size = pool_size
        self._max_retries = max_retries
        self._connection = None
        self._in_use = False
        self._health_check_interval = 30  # 健康检查间隔（秒）
        self._last_health_check = 0
        self._initialized = True
        
        logger.info(f"Spark连接池初始化完成，池大小: {pool_size}")
    
    def _health_check(self) -> bool:
        """执行健康检查"""
        current_time = time.time()
        
        # 避免过于频繁的健康检查
        if current_time - self._last_health_check < self._health_check_interval:
            return True
        
        self._last_health_check = current_time
        
        if self._connection is None:
            return False
        
        try:
            # 尝试简单操作验证连接
            self._connection.range(1).count()
            logger.debug("连接健康检查通过")
            return True
        except Exception as e:
            logger.warning(f"连接健康检查失败: {e}")
            return False
    
    def _create_connection(self) -> SparkSession:
        """创建新连接"""
        for attempt in range(self._max_retries):
            try:
                connection = SparkManager.get_session()
                logger.info(f"创建Spark连接成功，尝试次数: {attempt + 1}")
                return connection
            except Exception as e:
                logger.error(f"创建连接失败 (尝试 {attempt + 1}/{self._max_retries}): {e}")
                if attempt < self._max_retries - 1:
                    time.sleep(1 * (attempt + 1))
                else:
                    raise
    
    def get_connection(self) -> SparkSession:
        """
        获取连接
        
        Returns:
            SparkSession实例
        """
        with self._lock:
            # 检查现有连接是否健康
            if self._connection is not None and self._health_check():
                logger.debug("复用现有连接")
                self._in_use = True
                return self._connection
            
            # 创建新连接
            logger.info("创建新的Spark连接")
            self._connection = self._create_connection()
            self._in_use = True
            return self._connection
    
    def release_connection(self, connection: SparkSession):
        """
        释放连接
        
        Args:
            connection: 要释放的连接
        """
        with self._lock:
            if connection == self._connection:
                self._in_use = False
                logger.debug("连接已释放")
    
    def close_all(self):
        """关闭所有连接"""
        with self._lock:
            if self._connection is not None:
                try:
                    SparkManager.stop_session()
                    logger.info("所有连接已关闭")
                except Exception as e:
                    logger.error(f"关闭连接时出错: {e}")
                finally:
                    self._connection = None
                    self._in_use = False
    
    @property
    def is_active(self) -> bool:
        """检查连接池是否活跃"""
        return self._connection is not None and self._health_check()


class PooledDataProcessor:
    """
    使用连接池的数据处理器
    
    包装DataProcessor，使用连接池管理连接
    """
    
    def __init__(self):
        self._pool = SparkConnectionPool()
    
    def get_spark(self) -> SparkSession:
        """获取SparkSession"""
        return self._pool.get_connection()
    
    def release(self):
        """释放连接"""
        if hasattr(self, '_spark'):
            self._pool.release_connection(self._spark)
    
    def __enter__(self):
        """上下文管理器入口"""
        self._spark = self.get_spark()
        return self._spark
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """上下文管理器出口"""
        self.release()
        return False


# 全局连接池实例
_connection_pool = None


def get_connection_pool() -> SparkConnectionPool:
    """
    获取全局连接池实例
    
    Returns:
        SparkConnectionPool实例
    """
    global _connection_pool
    if _connection_pool is None:
        _connection_pool = SparkConnectionPool()
    return _connection_pool


@contextmanager
def pooled_spark_session():
    """
    使用连接池的SparkSession上下文管理器
    
    使用示例:
    ```python
    with pooled_spark_session() as spark:
        df = spark.read.csv("data.csv")
        df.show()
    ```
    """
    pool = get_connection_pool()
    spark = None
    try:
        spark = pool.get_connection()
        yield spark
    finally:
        if spark:
            pool.release_connection(spark)


def get_pooled_processor():
    """
    获取使用连接池的数据处理器
    
    Returns:
        PooledDataProcessor实例
    """
    return PooledDataProcessor()


# 健康检查线程
def start_health_check_thread(interval: int = 30):
    """
    启动健康检查线程
    
    Args:
        interval: 检查间隔（秒）
    """
    def health_check_worker():
        while True:
            try:
                time.sleep(interval)
                pool = get_connection_pool()
                if not pool.is_active:
                    logger.warning("连接池不健康，尝试重新连接")
                    try:
                        pool.get_connection()
                        logger.info("连接池已恢复")
                    except Exception as e:
                        logger.error(f"连接池恢复失败: {e}")
            except Exception as e:
                logger.error(f"健康检查线程异常: {e}")
    
    thread = threading.Thread(target=health_check_worker, daemon=True)
    thread.start()
    logger.info(f"健康检查线程已启动，间隔: {interval}秒")