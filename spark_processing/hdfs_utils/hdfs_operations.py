#!/usr/bin/env python3
"""
HDFS操作工具模块
提供HDFS文件系统的连接和操作功能
"""

import logging
from typing import Optional, List, Dict, Any

from pyspark.sql import SparkSession

logger = logging.getLogger(__name__)


class HDFSOperations:
    """
    HDFS操作类
    提供HDFS文件系统的连接、检查和操作功能
    """
    
    def __init__(self, spark: Optional[SparkSession] = None, namenode: Optional[str] = None):
        """
        初始化HDFS操作类
        
        Args:
            spark: SparkSession实例
            namenode: HDFS namenode地址
        """
        self.spark = spark
        self.namenode = namenode
        self._fs = None
        
    def _get_hdfs_filesystem(self) -> Any:
        """
        获取HDFS文件系统实例
        
        Returns:
            HDFS文件系统实例
        """
        if self._fs is None:
            if not self.spark:
                raise ValueError("SparkSession is required to access HDFS")
            
            try:
                from py4j.java_gateway import java_import
                jvm = self.spark._jvm
                java_import(jvm, "org.apache.hadoop.fs.FileSystem")
                java_import(jvm, "org.apache.hadoop.conf.Configuration")
                java_import(jvm, "org.apache.hadoop.fs.Path")
                
                conf = jvm.Configuration()
                if self.namenode:
                    self._fs = jvm.FileSystem.get(jvm.java.net.URI(self.namenode), conf)
                else:
                    self._fs = jvm.FileSystem.get(conf)
                
                logger.info("成功获取HDFS文件系统实例")
            except Exception as e:
                logger.error(f"获取HDFS文件系统实例失败: {e}")
                raise
        
        return self._fs
    
    def check_hdfs_availability(self) -> bool:
        """
        检查HDFS是否可用
        
        Returns:
            bool: HDFS是否可用
        """
        try:
            fs = self._get_hdfs_filesystem()
            # 尝试列出根目录
            from py4j.java_gateway import java_import
            jvm = self.spark._jvm
            java_import(jvm, "org.apache.hadoop.fs.Path")
            
            root_path = jvm.org.apache.hadoop.fs.Path("/")
            files = fs.listStatus(root_path)
            logger.info(f"HDFS可用，根目录文件数: {len(files)}")
            return True
        except Exception as e:
            logger.error(f"HDFS不可用: {str(e)}")
            return False
    
    def list_files(self, path: str) -> List[str]:
        """
        列出HDFS目录中的文件
        
        Args:
            path: HDFS路径
            
        Returns:
            List[str]: 文件列表
        """
        try:
            fs = self._get_hdfs_filesystem()
            from py4j.java_gateway import java_import
            jvm = self.spark._jvm
            java_import(jvm, "org.apache.hadoop.fs.Path")
            
            hdfs_path = jvm.org.apache.hadoop.fs.Path(path)
            status_list = fs.listStatus(hdfs_path)
            
            files = []
            for status in status_list:
                files.append(status.getPath().toString())
            
            logger.info(f"成功列出HDFS路径 {path} 中的文件，共 {len(files)} 个")
            return files
        except Exception as e:
            logger.error(f"列出HDFS文件失败: {e}")
            return []
    
    def exists(self, path: str) -> bool:
        """
        检查HDFS路径是否存在
        
        Args:
            path: HDFS路径
            
        Returns:
            bool: 路径是否存在
        """
        try:
            fs = self._get_hdfs_filesystem()
            from py4j.java_gateway import java_import
            jvm = self.spark._jvm
            java_import(jvm, "org.apache.hadoop.fs.Path")
            
            hdfs_path = jvm.org.apache.hadoop.fs.Path(path)
            exists = fs.exists(hdfs_path)
            logger.info(f"HDFS路径 {path} 存在: {exists}")
            return exists
        except Exception as e:
            logger.error(f"检查HDFS路径失败: {e}")
            return False
    
    def mkdir(self, path: str, recursive: bool = True) -> bool:
        """
        创建HDFS目录
        
        Args:
            path: HDFS路径
            recursive: 是否递归创建父目录
            
        Returns:
            bool: 是否创建成功
        """
        try:
            fs = self._get_hdfs_filesystem()
            from py4j.java_gateway import java_import
            jvm = self.spark._jvm
            java_import(jvm, "org.apache.hadoop.fs.Path")
            
            hdfs_path = jvm.org.apache.hadoop.fs.Path(path)
            if not fs.exists(hdfs_path):
                fs.mkdirs(hdfs_path)
                logger.info(f"成功创建HDFS目录: {path}")
                return True
            else:
                logger.info(f"HDFS目录已存在: {path}")
                return True
        except Exception as e:
            logger.error(f"创建HDFS目录失败: {e}")
            return False
    
    def delete(self, path: str, recursive: bool = True) -> bool:
        """
        删除HDFS路径
        
        Args:
            path: HDFS路径
            recursive: 是否递归删除
            
        Returns:
            bool: 是否删除成功
        """
        try:
            fs = self._get_hdfs_filesystem()
            from py4j.java_gateway import java_import
            jvm = self.spark._jvm
            java_import(jvm, "org.apache.hadoop.fs.Path")
            
            hdfs_path = jvm.org.apache.hadoop.fs.Path(path)
            if fs.exists(hdfs_path):
                fs.delete(hdfs_path, recursive)
                logger.info(f"成功删除HDFS路径: {path}")
                return True
            else:
                logger.info(f"HDFS路径不存在: {path}")
                return True
        except Exception as e:
            logger.error(f"删除HDFS路径失败: {e}")
            return False
    
    def copy_from_local(self, local_path: str, hdfs_path: str) -> bool:
        """
        从本地复制文件到HDFS
        
        Args:
            local_path: 本地文件路径
            hdfs_path: HDFS文件路径
            
        Returns:
            bool: 是否复制成功
        """
        try:
            fs = self._get_hdfs_filesystem()
            from py4j.java_gateway import java_import
            jvm = self.spark._jvm
            java_import(jvm, "org.apache.hadoop.fs.Path")
            
            local = jvm.org.apache.hadoop.fs.Path(local_path)
            hdfs = jvm.org.apache.hadoop.fs.Path(hdfs_path)
            fs.copyFromLocalFile(local, hdfs)
            logger.info(f"成功从本地复制文件到HDFS: {local_path} -> {hdfs_path}")
            return True
        except Exception as e:
            logger.error(f"从本地复制文件到HDFS失败: {e}")
            return False
    
    def copy_to_local(self, hdfs_path: str, local_path: str) -> bool:
        """
        从HDFS复制文件到本地
        
        Args:
            hdfs_path: HDFS文件路径
            local_path: 本地文件路径
            
        Returns:
            bool: 是否复制成功
        """
        try:
            fs = self._get_hdfs_filesystem()
            from py4j.java_gateway import java_import
            jvm = self.spark._jvm
            java_import(jvm, "org.apache.hadoop.fs.Path")
            
            hdfs = jvm.org.apache.hadoop.fs.Path(hdfs_path)
            local = jvm.org.apache.hadoop.fs.Path(local_path)
            fs.copyToLocalFile(hdfs, local)
            logger.info(f"成功从HDFS复制文件到本地: {hdfs_path} -> {local_path}")
            return True
        except Exception as e:
            logger.error(f"从HDFS复制文件到本地失败: {e}")
            return False
    
    def close(self):
        """
        关闭HDFS连接
        """
        try:
            if self._fs:
                self._fs.close()
                self._fs = None
                logger.info("成功关闭HDFS连接")
        except Exception as e:
            logger.error(f"关闭HDFS连接失败: {e}")


def check_hdfs_availability(spark: SparkSession, namenode: str) -> bool:
    """
    检查HDFS可用性的便捷函数
    
    Args:
        spark: SparkSession实例
        namenode: HDFS namenode地址
        
    Returns:
        bool: HDFS是否可用
    """
    hdfs_ops = HDFSOperations(spark, namenode)
    try:
        return hdfs_ops.check_hdfs_availability()
    finally:
        hdfs_ops.close()


def get_hdfs_file_size(spark: SparkSession, hdfs_path: str) -> Optional[int]:
    """
    获取HDFS文件大小
    
    Args:
        spark: SparkSession实例
        hdfs_path: HDFS文件路径
        
    Returns:
        Optional[int]: 文件大小（字节），如果失败返回None
    """
    hdfs_ops = HDFSOperations(spark)
    try:
        fs = hdfs_ops._get_hdfs_filesystem()
        from py4j.java_gateway import java_import
        jvm = spark._jvm
        java_import(jvm, "org.apache.hadoop.fs.Path")
        
        path = jvm.org.apache.hadoop.fs.Path(hdfs_path)
        if fs.exists(path):
            status = fs.getFileStatus(path)
            return status.getLen()
        else:
            logger.warning(f"HDFS文件不存在: {hdfs_path}")
            return None
    except Exception as e:
        logger.error(f"获取HDFS文件大小失败: {e}")
        return None
    finally:
        hdfs_ops.close()
