#!/usr/bin/env python3
"""
异步任务管理模块

实现任务队列、异步执行和进度追踪
"""

import logging
import threading
import time
import uuid
from typing import Dict, Any, Optional, Callable, List
from enum import Enum
from dataclasses import dataclass, field
from queue import Queue, PriorityQueue
from concurrent.futures import ThreadPoolExecutor, Future
import json
import os

logger = logging.getLogger(__name__)


class TaskStatus(Enum):
    """任务状态枚举"""
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


@dataclass
class Task:
    """任务数据类"""
    id: str
    name: str
    task_type: str
    status: TaskStatus = TaskStatus.PENDING
    priority: int = 5  # 1-10，数字越小优先级越高
    progress: float = 0.0
    result: Any = None
    error: Optional[str] = None
    created_at: float = field(default_factory=time.time)
    started_at: Optional[float] = None
    completed_at: Optional[float] = None
    user_id: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        return {
            'id': self.id,
            'name': self.name,
            'task_type': self.task_type,
            'status': self.status.value,
            'priority': self.priority,
            'progress': self.progress,
            'result': self.result,
            'error': self.error,
            'created_at': self.created_at,
            'started_at': self.started_at,
            'completed_at': self.completed_at,
            'user_id': self.user_id,
            'metadata': self.metadata
        }
    
    @property
    def duration(self) -> Optional[float]:
        """获取任务执行时长"""
        if self.started_at is None:
            return None
        end_time = self.completed_at or time.time()
        return end_time - self.started_at


class TaskManager:
    """
    任务管理器
    
    管理异步任务的提交、执行和监控
    """
    
    _instance = None
    _lock = threading.Lock()
    
    def __new__(cls):
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super(TaskManager, cls).__new__(cls)
                    cls._instance._initialized = False
        return cls._instance
    
    def __init__(self, max_workers: int = 3, task_timeout: int = 3600):
        """
        初始化任务管理器
        
        Args:
            max_workers: 最大工作线程数
            task_timeout: 任务超时时间（秒）
        """
        if self._initialized:
            return
        
        self._max_workers = max_workers
        self._task_timeout = task_timeout
        self._tasks: Dict[str, Task] = {}
        self._task_queue = PriorityQueue()
        self._executor = ThreadPoolExecutor(max_workers=max_workers)
        self._running = False
        self._worker_thread = None
        self._progress_callbacks: Dict[str, List[Callable]] = {}
        self._status_callbacks: Dict[str, List[Callable]] = {}
        
        # 任务存储目录
        self._task_storage_dir = 'data/tasks'
        os.makedirs(self._task_storage_dir, exist_ok=True)
        
        self._initialized = True
        logger.info(f"任务管理器初始化完成，最大工作线程: {max_workers}")
    
    def start(self):
        """启动任务管理器"""
        if self._running:
            return
        
        self._running = True
        self._worker_thread = threading.Thread(target=self._process_tasks, daemon=True)
        self._worker_thread.start()
        logger.info("任务管理器已启动")
    
    def stop(self):
        """停止任务管理器"""
        self._running = False
        if self._worker_thread:
            self._worker_thread.join(timeout=5)
        self._executor.shutdown(wait=True)
        logger.info("任务管理器已停止")
    
    def submit_task(self, name: str, task_type: str, 
                   task_func: Callable, *args, 
                   priority: int = 5, user_id: str = None,
                   metadata: Dict[str, Any] = None,
                   **kwargs) -> str:
        """
        提交任务
        
        Args:
            name: 任务名称
            task_type: 任务类型
            task_func: 任务执行函数
            priority: 优先级（1-10）
            user_id: 用户ID
            metadata: 元数据
            
        Returns:
            任务ID
        """
        task_id = str(uuid.uuid4())
        task = Task(
            id=task_id,
            name=name,
            task_type=task_type,
            priority=priority,
            user_id=user_id,
            metadata=metadata or {}
        )
        
        # 包装任务函数，添加进度回调支持
        wrapped_func = self._wrap_task_func(task, task_func, *args, **kwargs)
        
        # 存储任务
        self._tasks[task_id] = task
        
        # 添加到队列（优先级队列，数字越小优先级越高）
        self._task_queue.put((priority, time.time(), task_id, wrapped_func))
        
        logger.info(f"任务已提交: {task_id} - {name}")
        self._save_task(task)
        
        return task_id
    
    def _wrap_task_func(self, task: Task, task_func: Callable, *args, **kwargs):
        """包装任务函数，支持进度报告"""
        def wrapper():
            try:
                # 更新任务状态
                task.status = TaskStatus.RUNNING
                task.started_at = time.time()
                self._update_task(task)
                
                # 创建进度回调函数
                def progress_callback(progress: float, message: str = None):
                    task.progress = progress
                    if message:
                        task.metadata['progress_message'] = message
                    self._notify_progress(task)
                    self._save_task(task)
                
                # 将进度回调添加到kwargs
                kwargs['progress_callback'] = progress_callback
                
                # 执行任务
                result = task_func(*args, **kwargs)
                
                # 任务完成
                task.status = TaskStatus.COMPLETED
                task.progress = 100.0
                task.result = result
                task.completed_at = time.time()
                
                logger.info(f"任务完成: {task.id} - {task.name}")
                
            except Exception as e:
                # 任务失败
                task.status = TaskStatus.FAILED
                task.error = str(e)
                task.completed_at = time.time()
                logger.error(f"任务失败: {task.id} - {task.name}: {e}")
            
            finally:
                self._update_task(task)
                self._notify_status(task)
                self._save_task(task)
        
        return wrapper
    
    def _process_tasks(self):
        """处理任务队列"""
        while self._running:
            try:
                # 获取任务（带超时，以便检查_running状态）
                priority, submit_time, task_id, task_func = self._task_queue.get(timeout=1)
                
                # 提交到线程池执行
                future = self._executor.submit(task_func)
                
                # 添加超时控制
                def timeout_handler():
                    try:
                        future.result(timeout=self._task_timeout)
                    except TimeoutError:
                        logger.error(f"任务超时: {task_id}")
                        if task_id in self._tasks:
                            task = self._tasks[task_id]
                            task.status = TaskStatus.FAILED
                            task.error = "任务执行超时"
                            task.completed_at = time.time()
                            self._update_task(task)
                            self._save_task(task)
                
                # 启动超时监控线程
                threading.Thread(target=timeout_handler, daemon=True).start()
                
            except Exception as e:
                if self._running:
                    logger.error(f"处理任务时出错: {e}")
    
    def get_task(self, task_id: str) -> Optional[Task]:
        """获取任务信息"""
        return self._tasks.get(task_id)
    
    def get_user_tasks(self, user_id: str, status: TaskStatus = None) -> List[Task]:
        """获取用户的任务列表"""
        tasks = [task for task in self._tasks.values() if task.user_id == user_id]
        if status:
            tasks = [task for task in tasks if task.status == status]
        return sorted(tasks, key=lambda x: x.created_at, reverse=True)
    
    def cancel_task(self, task_id: str) -> bool:
        """取消任务"""
        if task_id not in self._tasks:
            return False
        
        task = self._tasks[task_id]
        if task.status in [TaskStatus.COMPLETED, TaskStatus.FAILED]:
            return False
        
        task.status = TaskStatus.CANCELLED
        task.completed_at = time.time()
        self._update_task(task)
        self._save_task(task)
        
        logger.info(f"任务已取消: {task_id}")
        return True
    
    def register_progress_callback(self, task_id: str, callback: Callable):
        """注册进度回调"""
        if task_id not in self._progress_callbacks:
            self._progress_callbacks[task_id] = []
        self._progress_callbacks[task_id].append(callback)
    
    def register_status_callback(self, task_id: str, callback: Callable):
        """注册状态回调"""
        if task_id not in self._status_callbacks:
            self._status_callbacks[task_id] = []
        self._status_callbacks[task_id].append(callback)
    
    def _notify_progress(self, task: Task):
        """通知进度更新"""
        callbacks = self._progress_callbacks.get(task.id, [])
        for callback in callbacks:
            try:
                callback(task.progress, task.metadata.get('progress_message'))
            except Exception as e:
                logger.error(f"进度回调执行失败: {e}")
    
    def _notify_status(self, task: Task):
        """通知状态更新"""
        callbacks = self._status_callbacks.get(task.id, [])
        for callback in callbacks:
            try:
                callback(task.status.value, task.result, task.error)
            except Exception as e:
                logger.error(f"状态回调执行失败: {e}")
    
    def _update_task(self, task: Task):
        """更新任务信息"""
        self._tasks[task.id] = task
    
    def _save_task(self, task: Task):
        """保存任务到文件"""
        try:
            task_file = os.path.join(self._task_storage_dir, f"{task.id}.json")
            with open(task_file, 'w', encoding='utf-8') as f:
                json.dump(task.to_dict(), f, ensure_ascii=False, indent=2)
        except Exception as e:
            logger.error(f"保存任务失败: {e}")
    
    def load_tasks(self):
        """从文件加载任务"""
        try:
            for filename in os.listdir(self._task_storage_dir):
                if filename.endswith('.json'):
                    task_file = os.path.join(self._task_storage_dir, filename)
                    with open(task_file, 'r', encoding='utf-8') as f:
                        data = json.load(f)
                        # 这里可以恢复任务对象
        except Exception as e:
            logger.error(f"加载任务失败: {e}")
    
    def get_statistics(self) -> Dict[str, Any]:
        """获取任务统计信息"""
        stats = {
            'total': len(self._tasks),
            'pending': 0,
            'running': 0,
            'completed': 0,
            'failed': 0,
            'cancelled': 0
        }
        
        for task in self._tasks.values():
            if task.status == TaskStatus.PENDING:
                stats['pending'] += 1
            elif task.status == TaskStatus.RUNNING:
                stats['running'] += 1
            elif task.status == TaskStatus.COMPLETED:
                stats['completed'] += 1
            elif task.status == TaskStatus.FAILED:
                stats['failed'] += 1
            elif task.status == TaskStatus.CANCELLED:
                stats['cancelled'] += 1
        
        return stats


# 全局任务管理器实例
_task_manager = None


def get_task_manager() -> TaskManager:
    """获取全局任务管理器实例"""
    global _task_manager
    if _task_manager is None:
        _task_manager = TaskManager()
        _task_manager.start()
    return _task_manager


def submit_async_task(name: str, task_type: str, 
                     task_func: Callable, *args,
                     priority: int = 5, user_id: str = None,
                     metadata: Dict[str, Any] = None,
                     **kwargs) -> str:
    """
    便捷函数：提交异步任务
    
    Args:
        name: 任务名称
        task_type: 任务类型
        task_func: 任务执行函数
        priority: 优先级
        user_id: 用户ID
        metadata: 元数据
        
    Returns:
        任务ID
    """
    manager = get_task_manager()
    return manager.submit_task(name, task_type, task_func, *args,
                              priority=priority, user_id=user_id,
                              metadata=metadata, **kwargs)


def get_task_status(task_id: str) -> Optional[Dict[str, Any]]:
    """便捷函数：获取任务状态"""
    manager = get_task_manager()
    task = manager.get_task(task_id)
    return task.to_dict() if task else None