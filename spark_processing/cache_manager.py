#!/usr/bin/env python3
"""
缓存管理器

用于缓存模型、预测结果和其他频繁访问的数据，提高系统性能
"""

import logging
import os
import pickle
from datetime import datetime, timedelta
from typing import Any, Dict, Optional

logger = logging.getLogger(__name__)


class CacheManager:
    """
    缓存管理器
    
    提供模型和预测结果的缓存功能
    """
    
    def __init__(self, cache_dir: str = "cache"):
        """
        初始化缓存管理器
        
        Args:
            cache_dir: 缓存目录路径
        """
        self.cache_dir = cache_dir
        self._ensure_cache_dir()
        self._cache: Dict[str, Dict] = {}
        self._load_cache()
    
    def _ensure_cache_dir(self):
        """
        确保缓存目录存在
        """
        if not os.path.exists(self.cache_dir):
            os.makedirs(self.cache_dir)
            logger.info(f"创建缓存目录: {self.cache_dir}")
    
    def _load_cache(self):
        """
        从磁盘加载缓存
        """
        cache_file = os.path.join(self.cache_dir, "cache.pkl")
        if os.path.exists(cache_file):
            try:
                with open(cache_file, 'rb') as f:
                    self._cache = pickle.load(f)
                logger.info(f"从磁盘加载缓存，共 {len(self._cache)} 个缓存项")
            except Exception as e:
                logger.error(f"加载缓存失败: {str(e)}")
                self._cache = {}
    
    def _save_cache(self):
        """
        将缓存保存到磁盘
        """
        cache_file = os.path.join(self.cache_dir, "cache.pkl")
        try:
            with open(cache_file, 'wb') as f:
                pickle.dump(self._cache, f)
            logger.info(f"缓存已保存到磁盘，共 {len(self._cache)} 个缓存项")
        except Exception as e:
            logger.error(f"保存缓存失败: {str(e)}")
    
    def get(self, key: str) -> Optional[Any]:
        """
        获取缓存
        
        Args:
            key: 缓存键
            
        Returns:
            缓存的值，如果不存在或已过期则返回None
        """
        if key not in self._cache:
            return None
        
        cache_item = self._cache[key]
        
        # 检查是否过期
        if 'expiry' in cache_item:
            expiry = datetime.fromisoformat(cache_item['expiry'])
            if datetime.now() > expiry:
                logger.info(f"缓存项 {key} 已过期")
                del self._cache[key]
                self._save_cache()
                return None
        
        logger.debug(f"从缓存获取: {key}")
        return cache_item['value']
    
    def set(self, key: str, value: Any, expire_seconds: Optional[int] = None) -> bool:
        """
        设置缓存
        
        Args:
            key: 缓存键
            value: 缓存值
            expire_seconds: 过期时间（秒）
            
        Returns:
            是否设置成功
        """
        try:
            cache_item = {
                'value': value,
                'created_at': datetime.now().isoformat()
            }
            
            if expire_seconds:
                expiry = datetime.now() + timedelta(seconds=expire_seconds)
                cache_item['expiry'] = expiry.isoformat()
            
            self._cache[key] = cache_item
            self._save_cache()
            logger.debug(f"缓存设置: {key}")
            return True
        except Exception as e:
            logger.error(f"设置缓存失败: {str(e)}")
            return False
    
    def delete(self, key: str) -> bool:
        """
        删除缓存
        
        Args:
            key: 缓存键
            
        Returns:
            是否删除成功
        """
        if key in self._cache:
            del self._cache[key]
            self._save_cache()
            logger.debug(f"缓存删除: {key}")
            return True
        return False
    
    def clear(self) -> bool:
        """
        清空缓存
        
        Returns:
            是否清空成功
        """
        try:
            self._cache = {}
            self._save_cache()
            logger.info("缓存已清空")
            return True
        except Exception as e:
            logger.error(f"清空缓存失败: {str(e)}")
            return False
    
    def get_model(self, model_path: str) -> Optional[Any]:
        """
        获取模型缓存
        
        Args:
            model_path: 模型路径
            
        Returns:
            模型对象，如果不存在则返回None
        """
        key = f"model:{model_path}"
        return self.get(key)
    
    def set_model(self, model_path: str, model: Any, expire_seconds: int = 3600) -> bool:
        """
        设置模型缓存
        
        Args:
            model_path: 模型路径
            model: 模型对象
            expire_seconds: 过期时间（秒），默认1小时
            
        Returns:
            是否设置成功
        """
        key = f"model:{model_path}"
        return self.set(key, model, expire_seconds)
    
    def get_prediction(self, customer_id: str) -> Optional[Dict]:
        """
        获取预测结果缓存
        
        Args:
            customer_id: 客户ID
            
        Returns:
            预测结果，如果不存在则返回None
        """
        key = f"prediction:{customer_id}"
        return self.get(key)
    
    def set_prediction(self, customer_id: str, prediction: Dict, expire_seconds: int = 3600) -> bool:
        """
        设置预测结果缓存
        
        Args:
            customer_id: 客户ID
            prediction: 预测结果
            expire_seconds: 过期时间（秒），默认1小时
            
        Returns:
            是否设置成功
        """
        key = f"prediction:{customer_id}"
        return self.set(key, prediction, expire_seconds)
    
    def get_dashboard_data(self) -> Optional[Dict]:
        """
        获取仪表盘数据缓存
        
        Returns:
            仪表盘数据，如果不存在则返回None
        """
        key = "dashboard:data"
        return self.get(key)
    
    def set_dashboard_data(self, data: Dict, expire_seconds: int = 300) -> bool:
        """
        设置仪表盘数据缓存
        
        Args:
            data: 仪表盘数据
            expire_seconds: 过期时间（秒），默认5分钟
            
        Returns:
            是否设置成功
        """
        key = "dashboard:data"
        return self.set(key, data, expire_seconds)
    
    def clear_expired(self) -> int:
        """
        清除过期的缓存
        
        Returns:
            清除的缓存项数量
        """
        expired_keys = []
        now = datetime.now()
        
        for key, cache_item in self._cache.items():
            if 'expiry' in cache_item:
                expiry = datetime.fromisoformat(cache_item['expiry'])
                if now > expiry:
                    expired_keys.append(key)
        
        for key in expired_keys:
            del self._cache[key]
        
        if expired_keys:
            self._save_cache()
            logger.info(f"清除了 {len(expired_keys)} 个过期缓存项")
        
        return len(expired_keys)


# 全局缓存管理器实例
cache_manager = CacheManager()


def get_cache_manager() -> CacheManager:
    """
    获取全局缓存管理器实例
    
    Returns:
        CacheManager实例
    """
    return cache_manager
