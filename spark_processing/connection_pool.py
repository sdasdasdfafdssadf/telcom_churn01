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
from .spark_core.spark_manager import SparkManager
from .spark_config.spark_config import get_spark_config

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
    
    def __init__(self, pool_size: int = None, max_retries: int = None, health_check_interval: int = None):
        """
        初始化连接池
        
        Args:
            pool_size: 连接池大小（Spark通常只需要1个连接）
            max_retries: 最大重试次数
            health_check_interval: 健康检查间隔（秒）
        """
        if self._initialized:
            return
        
        # 从配置文件获取参数
        config = get_spark_config()
        pool_config = config.get_pool_config()
        
        self._pool_size = pool_size or pool_config.get('pool_size', 1)
        self._max_retries = max_retries or pool_config.get('max_retries', 3)
        self._health_check_interval = health_check_interval or pool_config.get('health_check_interval', 30)
        
        self._connection = None
        self._in_use = False
        self._last_health_check = 0
        self._last_used_time = 0
        self._connection_creation_time = 0
        self._metrics = {
            'total_connections': 0,
            'failed_connections': 0,
            'successful_connections': 0,
            'connection_reuses': 0,
            'health_checks': 0,
            'failed_health_checks': 0
        }
        self._initialized = True
        
        logger.info(f"Spark连接池初始化完成，池大小: {self._pool_size}, 最大重试: {self._max_retries}, 健康检查间隔: {self._health_check_interval}秒")
    
    def _health_check(self) -> bool:
        """执行健康检查"""
        current_time = time.time()
        
        # 避免过于频繁的健康检查
        if current_time - self._last_health_check < self._health_check_interval:
            return True
        
        self._last_health_check = current_time
        self._metrics['health_checks'] += 1
        
        if self._connection is None:
            self._metrics['failed_health_checks'] += 1
            return False
        
        try:
            # 尝试简单操作验证连接
            self._connection.range(1).count()
            logger.debug("连接健康检查通过")
            return True
        except Exception as e:
            logger.warning(f"连接健康检查失败: {e}")
            self._metrics['failed_health_checks'] += 1
            return False
    
    def _create_connection(self) -> SparkSession:
        """创建新连接"""
        self._metrics['total_connections'] += 1
        
        for attempt in range(self._max_retries):
            try:
                connection = SparkManager.get_session()
                self._metrics['successful_connections'] += 1
                self._connection_creation_time = time.time()
                logger.info(f"创建Spark连接成功，尝试次数: {attempt + 1}")
                return connection
            except Exception as e:
                self._metrics['failed_connections'] += 1
                logger.error(f"创建连接失败 (尝试 {attempt + 1}/{self._max_retries}): {e}")
                if attempt < self._max_retries - 1:
                    # 指数退避策略
                    backoff_time = 2 ** attempt
                    logger.info(f"等待 {backoff_time} 秒后重试...")
                    time.sleep(backoff_time)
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
                self._metrics['connection_reuses'] += 1
                self._in_use = True
                self._last_used_time = time.time()
                return self._connection
            
            # 创建新连接
            logger.info("创建新的Spark连接")
            self._connection = self._create_connection()
            self._in_use = True
            self._last_used_time = time.time()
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
                self._last_used_time = time.time()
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
                    self._last_used_time = 0
                    self._connection_creation_time = 0
    
    @property
    def is_active(self) -> bool:
        """检查连接池是否活跃"""
        return self._connection is not None and self._health_check()
    
    @property
    def metrics(self) -> Dict[str, int]:
        """获取连接池指标"""
        return self._metrics.copy()
    
    @property
    def status(self) -> Dict[str, Any]:
        """获取连接池状态"""
        return {
            'is_active': self.is_active,
            'is_in_use': self._in_use,
            'pool_size': self._pool_size,
            'max_retries': self._max_retries,
            'health_check_interval': self._health_check_interval,
            'last_health_check': self._last_health_check,
            'last_used_time': self._last_used_time,
            'connection_creation_time': self._connection_creation_time,
            'metrics': self.metrics
        }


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
                
                # 检查连接池状态
                status = pool.status
                
                # 记录连接池状态
                logger.debug(f"连接池状态: {status}")
                
                # 检查连接是否健康
                if not pool.is_active:
                    logger.warning("连接池不健康，尝试重新连接")
                    try:
                        pool.get_connection()
                        logger.info("连接池已恢复")
                    except Exception as e:
                        logger.error(f"连接池恢复失败: {e}")
                
                # 检查空闲超时
                current_time = time.time()
                idle_time = current_time - status.get('last_used_time', 0)
                idle_timeout = 3600  # 1小时
                
                if idle_time > idle_timeout and status.get('is_in_use') is False:
                    logger.info(f"连接空闲时间过长 ({idle_time:.2f}秒)，关闭连接")
                    pool.close_all()
                    
            except Exception as e:
                logger.error(f"健康检查线程异常: {e}")
    
    thread = threading.Thread(target=health_check_worker, daemon=True)
    thread.start()
    logger.info(f"健康检查线程已启动，间隔: {interval}秒")