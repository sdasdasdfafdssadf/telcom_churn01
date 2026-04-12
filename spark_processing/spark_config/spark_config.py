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
    
    # 默认配置 - 根据集群配置优化
    DEFAULT_CONFIG = {
        'spark': {
            'master': 'spark://node1:7077',
            'app_name': 'TelcoChurnPrediction',
            'executor': {
                'memory': '4g',
                'cores': 2,
                'instances': 2,
            },
            'driver': {
                'memory': '4g',
                'max_result_size': '4g',
            },
            'network': {
                'timeout': '600s',
                'heartbeat_interval': '30s',
                'rpc_ask_timeout': '600s',
                'rpc_lookup_timeout': '600s',
            },
            'adaptive': {
                'enabled': True,
                'coalesce_partitions': True,
                'skew_join': True,
            },
            'scheduler': {
                'mode': 'FAIR',
            },
            'speculation': {
                'enabled': True,
                'interval': '100ms',
                'quantile': 0.95,
                'multiplier': 1.5,
            },
            'shuffle': {
                'partitions': 8,
            },
            'ui': {
                'enabled': True,
            },
            'broadcast': {
                'timeout': '300s',
                'auto_threshold': 10485760,
            },
            'task': {
                'max_failures': 3,
            },
            'checkpoint_dir': '/tmp/spark-checkpoints',
            'warehouse_dir': '/user/hive/warehouse',
        },
        'kafka': {
            'bootstrap_servers': 'node1:9092,node2:9092,node3:9092',
            'topic': 'telco-customer-data',
        },
        'hdfs': {
            'namenode': 'hdfs://node1:8020',
            'data_path': '/user/telco/data',
            'model_path': '/user/telco/models',
            'checkpoint_path': '/user/telco/checkpoints',
        },
        'hive': {
            'enabled': False,
            'metastore_uris': 'thrift://node1:9083',
        },
        'model': {
            'local_save_path': 'models/spark_model',
            'hdfs_save_path': '/user/telco/models',
            'type': 'random_forest',
            'cv_folds': 3,
        },
        'pool': {
            'pool_size': 1,
            'max_retries': 3,
            'health_check_interval': 30,
            'connection_timeout': 60,
            'idle_timeout': 3600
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
            'SPARK_EXECUTOR_INSTANCES': ['spark', 'executor', 'instances'],
            'SPARK_DRIVER_MEMORY': ['spark', 'driver', 'memory'],
            'SPARK_DRIVER_MAX_RESULT_SIZE': ['spark', 'driver', 'max_result_size'],
            'SPARK_DRIVER_HOST': ['spark', 'driver', 'host'],
            'SPARK_NETWORK_TIMEOUT': ['spark', 'network', 'timeout'],
            'SPARK_HEARTBEAT_INTERVAL': ['spark', 'network', 'heartbeat_interval'],
            'SPARK_DEPLOY_MODE': ['spark', 'deploy_mode'],
            'HDFS_NAMENODE': ['hdfs', 'namenode'],
            'KAFKA_BOOTSTRAP_SERVERS': ['kafka', 'bootstrap_servers'],
            'KAFKA_TOPIC': ['kafka', 'topic'],
            'HIVE_ENABLED': ['hive', 'enabled'],
            'HIVE_METASTORE_URIS': ['hive', 'metastore_uris'],
        }
        
        for env_var, path in env_mappings.items():
            value = os.getenv(env_var)
            if value is not None:
                if value.lower() in ('true', 'false'):
                    value = value.lower() == 'true'
                elif value.isdigit():
                    value = int(value)
                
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
    
    def _find_available_port(self, start_port: int, end_port: int) -> int:
        """
        找到可用的端口
        
        Args:
            start_port: 起始端口
            end_port: 结束端口
            
        Returns:
            可用的端口号
        """
        import socket
        for port in range(start_port, end_port + 1):
            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
                try:
                    s.bind(('', port))
                    return port
                except:
                    continue
        return start_port
    
    def _get_accessible_driver_ip(self, master_ip: str = "node1") -> str:
        """
        获取Executor能访问到的Driver IP
        """
        import socket
        import subprocess
        
        try:
            s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            s.settimeout(2)
            try:
                s.connect((socket.gethostbyname(master_ip), 7077))
                driver_ip = s.getsockname()[0]
                s.close()
                if driver_ip and not driver_ip.startswith("127."):
                    print(f"检测到Driver IP: {driver_ip}")
                    return driver_ip
            except:
                pass
        except Exception as e:
            print(f"方法1失败: {e}")
        
        try:
            import psutil
            master_network = ".".join(socket.gethostbyname(master_ip).split(".")[:3])
            
            for iface, addrs in psutil.net_if_addrs().items():
                for addr in addrs:
                    if addr.family == socket.AF_INET:
                        ip = addr.address
                        if ip.startswith(master_network):
                            print(f"找到同网段IP: {ip}")
                            return ip
        except Exception as e:
            print(f"方法2失败: {e}")
        
        try:
            result = subprocess.run(
                ['route', 'print', '-4'],
                capture_output=True, text=True, shell=True
            )
            lines = result.stdout.split('\n')
            for line in lines:
                if '192.168' in line and '接口' in line:
                    parts = line.split()
                    for part in parts:
                        if part.count('.') == 3 and '192.168' in part:
                            print(f"从路由表获取IP: {part}")
                            return part
        except Exception as e:
            print(f"方法3失败: {e}")
        
        try:
            driver_ip = socket.gethostbyname(socket.gethostname())
            if not driver_ip.startswith("127."):
                print(f"使用hostname解析IP: {driver_ip}")
                return driver_ip
        except Exception as e:
            print(f"方法4失败: {e}")
        
        fallback = '192.168.88.1'
        print(f"警告：所有方法失败，使用fallback IP: {fallback}")
        return fallback
    
    def get_spark_configs(self) -> Dict[str, str]:
        """获取Spark配置字典"""
        import socket
        import os
        
        spark_config = self._config.get('spark', {})
        executor_config = spark_config.get('executor', {})
        driver_config = spark_config.get('driver', {})
        network_config = spark_config.get('network', {})
        adaptive_config = spark_config.get('adaptive', {})
        scheduler_config = spark_config.get('scheduler', {})
        speculation_config = spark_config.get('speculation', {})
        shuffle_config = spark_config.get('shuffle', {})
        ui_config = spark_config.get('ui', {})
        broadcast_config = spark_config.get('broadcast', {})
        task_config = spark_config.get('task', {})
        
        deploy_mode = os.getenv('SPARK_DEPLOY_MODE', 'client')
        master = self.get_master()
        
        executor_memory = str(executor_config.get('memory', '4g'))
        executor_cores = str(executor_config.get('cores', 2))
        executor_instances = str(executor_config.get('instances', 2))
        driver_memory = str(driver_config.get('memory', '4g'))
        driver_max_result_size = str(driver_config.get('max_result_size', '4g'))
        network_timeout = network_config.get('timeout', '600s')
        heartbeat_interval = network_config.get('heartbeat_interval', '30s')
        rpc_ask_timeout = network_config.get('rpc_ask_timeout', '600s')
        rpc_lookup_timeout = network_config.get('rpc_lookup_timeout', '600s')
        
        configs = {
            'spark.executor.memory': executor_memory,
            'spark.executor.cores': executor_cores,
            'spark.executor.instances': executor_instances,
            'spark.driver.memory': driver_memory,
            'spark.driver.maxResultSize': driver_max_result_size,
            'spark.network.timeout': network_timeout,
            'spark.executor.heartbeatInterval': heartbeat_interval,
            'spark.rpc.askTimeout': rpc_ask_timeout,
            'spark.rpc.lookupTimeout': rpc_lookup_timeout,
            'spark.sql.adaptive.enabled': str(adaptive_config.get('enabled', True)).lower(),
            'spark.sql.adaptive.coalescePartitions.enabled': str(adaptive_config.get('coalesce_partitions', True)).lower(),
            'spark.sql.adaptive.skewJoin.enabled': str(adaptive_config.get('skew_join', True)).lower(),
            'spark.scheduler.mode': scheduler_config.get('mode', 'FAIR'),
            'spark.speculation': str(speculation_config.get('enabled', True)).lower(),
            'spark.speculation.interval': speculation_config.get('interval', '100ms'),
            'spark.speculation.quantile': str(speculation_config.get('quantile', 0.95)),
            'spark.speculation.multiplier': str(speculation_config.get('multiplier', 1.5)),
            'spark.sql.shuffle.partitions': str(shuffle_config.get('partitions', 8)),
            'spark.default.parallelism': str(shuffle_config.get('partitions', 8) * 2),
            'spark.ui.enabled': str(ui_config.get('enabled', True)).lower(),
            'spark.sql.broadcastTimeout': broadcast_config.get('timeout', '300s'),
            'spark.sql.autoBroadcastJoinThreshold': str(broadcast_config.get('auto_threshold', 10485760)),
            'spark.task.maxFailures': str(task_config.get('max_failures', 3)),
            'spark.dynamicAllocation.enabled': 'false',
            'spark.sql.warehouse.dir': str(spark_config.get('warehouse_dir', '/user/hive/warehouse')),
            'spark.submit.deployMode': deploy_mode,
            'spark.driver.bindAddress': '0.0.0.0',
            'spark.eventLog.enabled': 'false',
            'spark.shuffle.service.enabled': 'false',
        }
        
        if deploy_mode == 'client':
            driver_ip = os.getenv('SPARK_DRIVER_HOST')
            if not driver_ip:
                master_ip = master.split('://')[1].split(':')[0] if '://' in master else master.split(':')[0]
                driver_ip = self._get_accessible_driver_ip(master_ip)
            
            driver_port = self._find_available_port(7000, 7100)
            
            configs.update({
                'spark.driver.host': driver_ip,
                'spark.driver.port': str(driver_port),
            })
            
            print(f"Spark Driver 配置:")
            print(f"  绑定地址: {driver_ip}:{driver_port}")
            print(f"  请确保虚拟机内能访问此地址！")
        
        return configs
    
    def get_master(self) -> str:
        """获取Spark Master地址"""
        return self.get('spark', 'master', default='spark://node1:7077')
    
    def get_app_name(self) -> str:
        """获取应用名称"""
        return self.get('spark', 'app_name', default='TelcoChurnPrediction')
    
    def is_hive_enabled(self) -> bool:
        """是否启用Hive支持"""
        return self.get('hive', 'enabled', default=False)
    
    def get_hive_metastore_uris(self) -> str:
        """获取Hive Metastore URI"""
        return self.get('hive', 'metastore_uris', default='thrift://node1:9083')
    
    def get_kafka_config(self) -> Dict[str, str]:
        """获取Kafka配置"""
        return {
            'bootstrap.servers': self.get('kafka', 'bootstrap_servers', 
                                        default='node1:9092,node2:9092,node3:9092'),
            'topic': self.get('kafka', 'topic', default='telco-customer-data'),
        }
    
    def get_hdfs_config(self) -> Dict[str, str]:
        """获取HDFS配置"""
        return {
            'namenode': self.get('hdfs', 'namenode', default='hdfs://node1:8020'),
            'data_path': self.get('hdfs', 'data_path', default='/user/telco/data'),
            'model_path': self.get('hdfs', 'model_path', default='/user/telco/models'),
            'checkpoint_path': self.get('hdfs', 'checkpoint_path', default='/user/telco/checkpoints'),
        }
    
    def get_model_config(self) -> Dict[str, str]:
        """获取模型配置"""
        return {
            'local_save_path': self.get('model', 'local_save_path', default='models/spark_model'),
            'hdfs_save_path': self.get('model', 'hdfs_save_path', default='/user/telco/models'),
            'type': self.get('model', 'type', default='random_forest'),
            'cv_folds': self.get('model', 'cv_folds', default=3),
        }
    
    def get_pool_config(self) -> Dict[str, Any]:
        """获取连接池配置"""
        return {
            'pool_size': self.get('pool', 'pool_size', default=1),
            'max_retries': self.get('pool', 'max_retries', default=3),
            'health_check_interval': self.get('pool', 'health_check_interval', default=30),
            'connection_timeout': self.get('pool', 'connection_timeout', default=60),
            'idle_timeout': self.get('pool', 'idle_timeout', default=3600)
        }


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
