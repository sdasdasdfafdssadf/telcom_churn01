#!/usr/bin/env python3
"""
Spark配置管理模块
统一管理Spark集群配置，支持从配置文件或环境变量读取
"""

import os
import yaml
from typing import Dict, Any, Optional


class SparkConfig:
    """Spark配置管理类"""
    
    # 默认配置
    DEFAULT_CONFIG = {
        'spark': {
            'master': 'local[*]',
            'app_name': 'TelcoChurnPrediction',
            'executor': {
                'memory': '2g',
                'cores': 2,
            },
            'driver': {
                'memory': '2g',
            },
            'network': {
                'timeout': '60s',
                'heartbeat_interval': '10s',
            },
            'adaptive': {
                'enabled': True,
                'coalesce_partitions': True,
            },
            'dynamic_allocation': {
                'enabled': False,
            },
            'checkpoint_dir': '/tmp/spark-checkpoints',
            'warehouse_dir': '/user/hive/warehouse',
        },
        'kafka': {
            'bootstrap_servers': '192.168.88.101:9092,192.168.88.102:9092,192.168.88.103:9092',
            'topic': 'telco-customer-data',
        },
        'hdfs': {
            'namenode': 'hdfs://192.168.88.101:9870',
            'data_path': '/user/telco/data',
        },
        'hive': {
            'enabled': False,
            'metastore_uris': 'thrift://192.168.88.101:9083',
        }
    }
    
    def __init__(self, config_path: Optional[str] = None):
        """
        初始化配置
        
        Args:
            config_path: 配置文件路径，如果为None则使用默认配置
        """
        self._config = self._load_config(config_path)
    
    def _load_config(self, config_path: Optional[str]) -> Dict[str, Any]:
        """
        加载配置
        
        优先级：环境变量 > 配置文件 > 默认配置
        """
        config = self.DEFAULT_CONFIG.copy()
        
        # 从配置文件加载
        if config_path and os.path.exists(config_path):
            with open(config_path, 'r', encoding='utf-8') as f:
                file_config = yaml.safe_load(f)
                if file_config:
                    config = self._merge_config(config, file_config)
        
        # 从环境变量加载（覆盖配置文件）
        config = self._load_from_env(config)
        
        return config
    
    def _merge_config(self, base: Dict, override: Dict) -> Dict:
        """递归合并配置"""
        result = base.copy()
        for key, value in override.items():
            if key in result and isinstance(result[key], dict) and isinstance(value, dict):
                result[key] = self._merge_config(result[key], value)
            else:
                result[key] = value
        return result
    
    def _load_from_env(self, config: Dict) -> Dict:
        """从环境变量加载配置"""
        env_mappings = {
            'SPARK_MASTER': ['spark', 'master'],
            'SPARK_APP_NAME': ['spark', 'app_name'],
            'SPARK_EXECUTOR_MEMORY': ['spark', 'executor', 'memory'],
            'SPARK_EXECUTOR_CORES': ['spark', 'executor', 'cores'],
            'SPARK_DRIVER_MEMORY': ['spark', 'driver', 'memory'],
            'SPARK_NETWORK_TIMEOUT': ['spark', 'network', 'timeout'],
            'KAFKA_BOOTSTRAP_SERVERS': ['kafka', 'bootstrap_servers'],
            'KAFKA_TOPIC': ['kafka', 'topic'],
            'HDFS_NAMENODE': ['hdfs', 'namenode'],
            'HIVE_ENABLED': ['hive', 'enabled'],
            'HIVE_METASTORE_URIS': ['hive', 'metastore_uris'],
        }
        
        for env_var, path in env_mappings.items():
            value = os.getenv(env_var)
            if value is not None:
                # 处理布尔值
                if value.lower() in ('true', 'false'):
                    value = value.lower() == 'true'
                # 处理数字
                elif value.isdigit():
                    value = int(value)
                
                # 设置配置值
                current = config
                for key in path[:-1]:
                    current = current.setdefault(key, {})
                current[path[-1]] = value
        
        return config
    
    def get(self, *keys: str, default: Any = None) -> Any:
        """
        获取配置值
        
        Args:
            *keys: 配置键路径
            default: 默认值
            
        Returns:
            配置值
        """
        current = self._config
        for key in keys:
            if isinstance(current, dict) and key in current:
                current = current[key]
            else:
                return default
        return current
    
    def get_spark_configs(self) -> Dict[str, str]:
        """获取Spark配置字典"""
        spark_config = self._config.get('spark', {})
        
        configs = {
            'spark.executor.memory': str(spark_config.get('executor', {}).get('memory', '2g')),
            'spark.executor.cores': str(spark_config.get('executor', {}).get('cores', 2)),
            'spark.driver.memory': str(spark_config.get('driver', {}).get('memory', '2g')),
            'spark.network.timeout': str(spark_config.get('network', {}).get('timeout', '60s')),
            'spark.executor.heartbeatInterval': str(spark_config.get('network', {}).get('heartbeat_interval', '10s')),
            'spark.sql.adaptive.enabled': str(spark_config.get('adaptive', {}).get('enabled', True)).lower(),
            'spark.sql.adaptive.coalescePartitions.enabled': str(spark_config.get('adaptive', {}).get('coalesce_partitions', True)).lower(),
            'spark.dynamicAllocation.enabled': str(spark_config.get('dynamic_allocation', {}).get('enabled', False)).lower(),
            'spark.sql.warehouse.dir': str(spark_config.get('warehouse_dir', '/user/hive/warehouse')),
        }
        
        return configs
    
    def get_master(self) -> str:
        """获取Spark Master地址"""
        return self.get('spark', 'master', default='spark://192.168.88.101:7077')
    
    def get_app_name(self) -> str:
        """获取应用名称"""
        return self.get('spark', 'app_name', default='TelcoChurnPrediction')
    
    def is_hive_enabled(self) -> bool:
        """是否启用Hive支持"""
        return self.get('hive', 'enabled', default=False)
    
    def get_hive_metastore_uris(self) -> str:
        """获取Hive Metastore URI"""
        return self.get('hive', 'metastore_uris', default='thrift://192.168.88.101:9083')
    
    def get_kafka_config(self) -> Dict[str, str]:
        """获取Kafka配置"""
        return {
            'bootstrap.servers': self.get('kafka', 'bootstrap_servers', 
                                        default='192.168.88.101:9092,192.168.88.102:9092,192.168.88.103:9092'),
            'topic': self.get('kafka', 'topic', default='telco-customer-data'),
        }
    
    def get_hdfs_config(self) -> Dict[str, str]:
        """获取HDFS配置"""
        return {
            'namenode': self.get('hdfs', 'namenode', default='hdfs://192.168.88.101:9870'),
            'data_path': self.get('hdfs', 'data_path', default='/user/telco/data'),
            'model_path': self.get('hdfs', 'model_path', default='/user/telco/models'),
        }
    
    def get_model_config(self) -> Dict[str, str]:
        """获取模型配置"""
        return {
            'local_save_path': self.get('model', 'local_save_path', default='models/spark_model'),
            'hdfs_save_path': self.get('model', 'hdfs_save_path', default='/user/telco/models'),
            'local_feature_pipeline_path': self.get('model', 'local_feature_pipeline_path', default='models/feature_pipeline'),
            'hdfs_feature_pipeline_path': self.get('model', 'hdfs_feature_pipeline_path', default='/user/telco/feature_pipelines'),
            'type': self.get('model', 'type', default='random_forest'),
            'cv_folds': self.get('model', 'cv_folds', default=3),
        }
    
    def get_model_param_grid(self, model_type: str) -> Dict[str, list]:
        """获取模型参数网格"""
        return self.get('model', 'param_grid', model_type, default={})


# 全局配置实例
_spark_config = None


def get_spark_config(config_path: Optional[str] = None) -> SparkConfig:
    """
    获取Spark配置实例（单例模式）
    
    Args:
        config_path: 配置文件路径
        
    Returns:
        SparkConfig实例
    """
    global _spark_config
    if _spark_config is None:
        _spark_config = SparkConfig(config_path)
    return _spark_config


def reset_spark_config():
    """重置配置实例（用于测试）"""
    global _spark_config
    _spark_config = None
