#!/usr/bin/env python3
"""
任务管理API视图

提供任务提交、查询、取消等API接口
"""

import json
import logging
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt

from spark_processing.task_manager import get_task_manager, TaskStatus, submit_async_task
from spark_processing.data_processor import DataProcessor
from spark_processing.model_training.model_trainer import ModelTrainer

logger = logging.getLogger(__name__)


@csrf_exempt
def submit_task(request):
    """提交任务API"""
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            task_type = data.get('task_type')
            task_name = data.get('name', '未命名任务')
            priority = data.get('priority', 5)
            params = data.get('params', {})
            
            # 获取当前用户
            user_id = request.user.id if request.user.is_authenticated else None
            
            # 根据任务类型创建对应的任务函数
            if task_type == 'data_processing':
                task_func = _create_data_processing_task(params)
            elif task_type == 'model_training':
                task_func = _create_model_training_task(params)
            elif task_type == 'batch_prediction':
                task_func = _create_batch_prediction_task(params)
            else:
                return JsonResponse({
                    'status': 'error',
                    'message': f'未知的任务类型: {task_type}'
                })
            
            # 提交任务
            task_id = submit_async_task(
                name=task_name,
                task_type=task_type,
                task_func=task_func,
                priority=priority,
                user_id=str(user_id) if user_id else None,
                metadata={
                    'params': params,
                    'submitted_by': request.user.username if request.user.is_authenticated else 'anonymous'
                }
            )
            
            return JsonResponse({
                'status': 'success',
                'task_id': task_id,
                'message': '任务已提交'
            })
            
        except Exception as e:
            logger.error(f"提交任务失败: {e}")
            return JsonResponse({
                'status': 'error',
                'message': str(e)
            })
    
    return JsonResponse({'status': 'error', 'message': 'Method not allowed'})


@csrf_exempt
def get_task(request, task_id):
    """获取任务状态API"""
    if request.method == 'GET':
        try:
            manager = get_task_manager()
            task = manager.get_task(task_id)
            
            if task is None:
                return JsonResponse({
                    'status': 'error',
                    'message': '任务不存在'
                })
            
            return JsonResponse({
                'status': 'success',
                'task': task.to_dict()
            })
            
        except Exception as e:
            logger.error(f"获取任务状态失败: {e}")
            return JsonResponse({
                'status': 'error',
                'message': str(e)
            })
    
    return JsonResponse({'status': 'error', 'message': 'Method not allowed'})


@csrf_exempt
def list_tasks(request):
    """获取任务列表API"""
    if request.method == 'GET':
        try:
            manager = get_task_manager()
            
            # 获取当前用户
            user_id = request.user.id if request.user.is_authenticated else None
            
            # 获取状态过滤参数
            status_filter = request.GET.get('status')
            
            # 获取任务列表
            if user_id:
                status_enum = TaskStatus(status_filter) if status_filter else None
                tasks = manager.get_user_tasks(str(user_id), status_enum)
            else:
                # 如果没有用户，返回所有任务（仅管理员）
                tasks = list(manager._tasks.values())
            
            return JsonResponse({
                'status': 'success',
                'tasks': [task.to_dict() for task in tasks]
            })
            
        except Exception as e:
            logger.error(f"获取任务列表失败: {e}")
            return JsonResponse({
                'status': 'error',
                'message': str(e)
            })
    
    return JsonResponse({'status': 'error', 'message': 'Method not allowed'})


@csrf_exempt
def cancel_task(request, task_id):
    """取消任务API"""
    if request.method == 'POST':
        try:
            manager = get_task_manager()
            
            # 检查任务是否存在
            task = manager.get_task(task_id)
            if task is None:
                return JsonResponse({
                    'status': 'error',
                    'message': '任务不存在'
                })
            
            # 检查权限
            user_id = request.user.id if request.user.is_authenticated else None
            if task.user_id != str(user_id) and not request.user.is_staff:
                return JsonResponse({
                    'status': 'error',
                    'message': '无权取消此任务'
                })
            
            # 取消任务
            success = manager.cancel_task(task_id)
            
            if success:
                return JsonResponse({
                    'status': 'success',
                    'message': '任务已取消'
                })
            else:
                return JsonResponse({
                    'status': 'error',
                    'message': '任务无法取消（可能已完成或失败）'
                })
            
        except Exception as e:
            logger.error(f"取消任务失败: {e}")
            return JsonResponse({
                'status': 'error',
                'message': str(e)
            })
    
    return JsonResponse({'status': 'error', 'message': 'Method not allowed'})


@csrf_exempt
def get_task_statistics(request):
    """获取任务统计信息API"""
    if request.method == 'GET':
        try:
            manager = get_task_manager()
            stats = manager.get_statistics()
            
            return JsonResponse({
                'status': 'success',
                'statistics': stats
            })
            
        except Exception as e:
            logger.error(f"获取任务统计失败: {e}")
            return JsonResponse({
                'status': 'error',
                'message': str(e)
            })
    
    return JsonResponse({'status': 'error', 'message': 'Method not allowed'})


def _create_data_processing_task(params):
    """创建数据处理任务"""
    def task_func(progress_callback=None, **kwargs):
        file_path = params.get('file_path')
        operations = params.get('operations', [])
        
        if progress_callback:
            progress_callback(0, '开始数据处理')
        
        try:
            # 导入数据管理模块的处理功能
            import requests
            import json
            
            if progress_callback:
                progress_callback(20, '准备处理数据')
            
            if progress_callback:
                progress_callback(40, '调用数据处理API')
            
            # 调用data_management模块的数据处理API
            response = requests.post(
                'http://localhost:8000/api/data/process/',
                json={'file_path': file_path}
            )
            
            if progress_callback:
                progress_callback(70, '处理结果')
            
            result = response.json()
            if result.get('status') == 'success':
                if progress_callback:
                    progress_callback(100, '数据处理完成')
                
                return {
                    'record_count': result.get('processed_records', 0),
                    'operations_completed': len(operations),
                    'cleaned_records': result.get('cleaned_records', 0),
                    'features_created': result.get('features_created', 0)
                }
            else:
                raise Exception(f"数据处理失败: {result.get('message', '未知错误')}")
        except Exception as e:
            logger.error(f"数据处理任务失败: {e}")
            import traceback
            logger.error(traceback.format_exc())
            raise
    
    return task_func


def _create_model_training_task(params):
    """创建模型训练任务"""
    def task_func(progress_callback=None, **kwargs):
        file_path = params.get('file_path')
        model_type = params.get('model_type', 'random_forest')
        
        if progress_callback:
            progress_callback(0, '开始模型训练')
        
        try:
            # 导入模型训练模块的功能
            import requests
            import json
            
            if progress_callback:
                progress_callback(20, '准备训练数据')
            
            if progress_callback:
                progress_callback(40, '调用模型训练API')
            
            # 调用模型训练API（假设存在这样的API）
            # 注意：这里需要根据实际的模型训练API进行调整
            response = requests.post(
                'http://localhost:8000/api/model/train/',
                json={
                    'file_path': file_path,
                    'model_type': model_type,
                    'model_path': params.get('model_path', f'models/{model_type}_model')
                }
            )
            
            if progress_callback:
                progress_callback(70, '处理训练结果')
            
            result = response.json()
            if result.get('status') == 'success':
                if progress_callback:
                    progress_callback(100, '模型训练完成')
                
                return {
                    'model_type': model_type,
                    'model_path': result.get('model_path', ''),
                    'record_count': result.get('record_count', 0)
                }
            else:
                raise Exception(f"模型训练失败: {result.get('message', '未知错误')}")
        except Exception as e:
            logger.error(f"模型训练任务失败: {e}")
            import traceback
            logger.error(traceback.format_exc())
            raise
    
    return task_func


def _create_batch_prediction_task(params):
    """创建批量预测任务"""
    def task_func(progress_callback=None, **kwargs):
        file_path = params.get('file_path')
        
        if progress_callback:
            progress_callback(0, '开始批量预测')
        
        try:
            # 导入预测模块的批量预测功能
            import requests
            import json
            import tempfile
            import os
            
            if progress_callback:
                progress_callback(20, '准备预测数据')
            
            # 读取文件内容
            with open(file_path, 'rb') as f:
                file_content = f.read()
            
            if progress_callback:
                progress_callback(40, '调用预测API')
            
            # 调用prediction模块的批量预测API
            response = requests.post(
                'http://localhost:8000/api/prediction/batch_predict/',
                files={'file': open(file_path, 'rb')}
            )
            
            if progress_callback:
                progress_callback(70, '处理预测结果')
            
            result = response.json()
            if result.get('status') == 'success':
                predictions = result.get('results', [])
                
                # 保存预测结果
                output_path = params.get('output_path', 'data/predictions')
                if not os.path.exists(output_path):
                    os.makedirs(output_path)
                
                output_file = os.path.join(output_path, 'predictions.json')
                with open(output_file, 'w', encoding='utf-8') as f:
                    json.dump(predictions, f, ensure_ascii=False, indent=2)
                
                if progress_callback:
                    progress_callback(100, '批量预测完成')
                
                return {
                    'total_records': len(predictions),
                    'output_path': output_file,
                    'predictions_count': len(predictions)
                }
            else:
                raise Exception(f"预测失败: {result.get('message', '未知错误')}")
        except Exception as e:
            logger.error(f"批量预测任务失败: {e}")
            import traceback
            logger.error(traceback.format_exc())
            raise
    
    return task_func