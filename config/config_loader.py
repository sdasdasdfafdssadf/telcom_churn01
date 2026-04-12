#!/usr/bin/env python3
"""
统一配置加载器
从多个配置文件中加载配置，并支持环境变量覆盖
"""

import os
import yaml
from typing import Dict, Any, Optional
import logging

logger = logging.getLogger(__name__)


class ConfigLoader:
    """
    统一配置加载器
    支持从多个YAML配置文件加载配置，并支持环境变量覆盖
    """
    
    def __init__(self, config_dir: str = "config"):
        """
        初始化配置加载器
        
        Args:
            config_dir: 配置文件目录
        """
        self.config_dir = config_dir
        self._config = {}
        self._loaded_files = []
    
    def load_config(self, files: Optional[list] = None) -> Dict[str, Any]:
        """
        加载配置文件
        
        Args:
            files: 要加载的配置文件列表，如果为None则加载所有YAML文件
            
        Returns:
            Dict[str, Any]: 合并后的配置
        """
        if files is None:
            # 加载所有YAML文件
            files = [f for f in os.listdir(self.config_dir) if f.endswith('.yaml') or f.endswith('.yml')]
        
        for file in files:
            file_path = os.path.join(self.config_dir, file)
            if os.path.exists(file_path):
                self._load_file(file_path)
            else:
                logger.warning(f"配置文件不存在: {file_path}")
        
        # 从环境变量加载配置（覆盖文件配置）
        self._load_from_env()
        
        return self._config
    
    def _load_file(self, file_path: str):
        """
        加载单个配置文件
        
        Args:
            file_path: 配置文件路径
        """
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                config = yaml.safe_load(f)
                if config:
                    self._config = self._merge_config(self._config, config)
                    self._loaded_files.append(file_path)
                    logger.info(f"成功加载配置文件: {file_path}")
        except Exception as e:
            logger.error(f"加载配置文件失败: {file_path}, 错误: {e}")
    
    def _merge_config(self, base: Dict[str, Any], override: Dict[str, Any]) -> Dict[str, Any]:
        """
        递归合并配置
        
        Args:
            base: 基础配置
            override: 覆盖配置
            
        Returns:
            Dict[str, Any]: 合并后的配置
        """
        result = base.copy()
        for key, value in override.items():
            if key in result and isinstance(result[key], dict) and isinstance(value, dict):
                result[key] = self._merge_config(result[key], value)
            else:
                result[key] = value
        return result
    
    def _load_from_env(self):
        """
        从环境变量加载配置
        环境变量格式: CONFIG_<SECTION>_<KEY> = value
        例如: CONFIG_DATABASE_PASSWORD = 123456
        """
        for key, value in os.environ.items():
            if key.startswith('CONFIG_'):
                # 解析环境变量名
                parts = key[7:].split('_')  # 移除CONFIG_前缀
                if len(parts) >= 2:
                    # 构建配置路径
                    config_path = []
                    for part in parts:
                        # 转换为小写，保持下划线
                        config_path.append(part.lower())
                    
                    # 设置配置值
                    self._set_config_value(self._config, config_path, value)
                    logger.info(f"从环境变量加载配置: {key} = {value}")
    
    def _set_config_value(self, config: Dict[str, Any], path: list, value: str):
        """
        设置配置值
        
        Args:
            config: 配置字典
            path: 配置路径
            value: 配置值
        """
        current = config
        for key in path[:-1]:
            if key not in current:
                current[key] = {}
            current = current[key]
        
        # 尝试转换值类型
        final_key = path[-1]
        try:
            # 尝试转换为数字
            if value.isdigit():
                current[final_key] = int(value)
            elif '.' in value and all(part.isdigit() for part in value.split('.')):
                current[final_key] = float(value)
            # 尝试转换为布尔值
            elif value.lower() == 'true':
                current[final_key] = True
            elif value.lower() == 'false':
                current[final_key] = False
            # 尝试转换为列表
            elif value.startswith('[') and value.endswith(']'):
                import ast
                current[final_key] = ast.literal_eval(value)
            else:
                current[final_key] = value
        except Exception:
            current[final_key] = value
    
    def get(self, *keys: str, default: Any = None) -> Any:
        """
        获取配置值
        
        Args:
            *keys: 配置键路径
            default: 默认值
            
        Returns:
            Any: 配置值
        """
        current = self._config
        for key in keys:
            if isinstance(current, dict) and key in current:
                current = current[key]
            else:
                return default
        return current
    
    def get_spark_config(self) -> Dict[str, Any]:
        """
        获取Spark配置
        
        Returns:
            Dict[str, Any]: Spark配置
        """
        return self.get('spark', default={})
    
    def get_hdfs_config(self) -> Dict[str, Any]:
        """
        获取HDFS配置
        
        Returns:
            Dict[str, Any]: HDFS配置
        """
        return self.get('hdfs', default={})
    
    def get_model_config(self) -> Dict[str, Any]:
        """
        获取模型配置
        
        Returns:
            Dict[str, Any]: 模型配置
        """
        return self.get('model', default={})
    
    def get_app_config(self) -> Dict[str, Any]:
        """
        获取应用配置
        
        Returns:
            Dict[str, Any]: 应用配置
        """
        return self.get('app', default={})
    
    def get_server_config(self) -> Dict[str, Any]:
        """
        获取服务器配置
        
        Returns:
            Dict[str, Any]: 服务器配置
        """
        return self.get('server', default={})
    
    def get_database_config(self) -> Dict[str, Any]:
        """
        获取数据库配置
        
        Returns:
            Dict[str, Any]: 数据库配置
        """
        return self.get('database', default={})
    
    def get_cors_config(self) -> Dict[str, Any]:
        """
        获取CORS配置
        
        Returns:
            Dict[str, Any]: CORS配置
        """
        return self.get('cors', default={})
    
    def get_security_config(self) -> Dict[str, Any]:
        """
        获取安全配置
        
        Returns:
            Dict[str, Any]: 安全配置
        """
        return self.get('security', default={})
    
    def get_task_config(self) -> Dict[str, Any]:
        """
        获取任务配置
        
        Returns:
            Dict[str, Any]: 任务配置
        """
        return self.get('task', default={})
    
    def get_cache_config(self) -> Dict[str, Any]:
        """
        获取缓存配置
        
        Returns:
            Dict[str, Any]: 缓存配置
        """
        return self.get('cache', default={})
    
    def get_upload_config(self) -> Dict[str, Any]:
        """
        获取上传配置
        
        Returns:
            Dict[str, Any]: 上传配置
        """
        return self.get('upload', default={})
    
    def reload(self):
        """
        重新加载配置
        """
        self._config = {}
        self._loaded_files = []
        self.load_config()
        logger.info("配置已重新加载")
    
    def get_loaded_files(self) -> list:
        """
        获取已加载的配置文件列表
        
        Returns:
            list: 已加载的配置文件列表
        """
        return self._loaded_files
    
    def get_config(self) -> Dict[str, Any]:
        """
        获取完整配置
        
        Returns:
            Dict[str, Any]: 完整配置
        """
        return self._config


# 全局配置加载器实例
_config_loader = None


def get_config_loader(config_dir: str = "config") -> ConfigLoader:
    """
    获取配置加载器实例（单例模式）
    
    Args:
        config_dir: 配置文件目录
        
    Returns:
        ConfigLoader: 配置加载器实例
    """
    global _config_loader
    if _config_loader is None:
        _config_loader = ConfigLoader(config_dir)
        _config_loader.load_config()
    return _config_loader


def reset_config_loader():
    """
    重置配置加载器（用于测试）
    """
    global _config_loader
    _config_loader = None
    logger.info("配置加载器已重置")
