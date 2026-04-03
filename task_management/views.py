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
from spark_processing.model_trainer import ModelTrainer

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
        
        # 使用连接池的DataProcessor
        with DataProcessor(use_pool=True) as processor:
            if progress_callback:
                progress_callback(20, '加载数据')
            
            df = processor.load_data(file_path)
            
            if progress_callback:
                progress_callback(50, '处理数据')
            
            # 执行各种操作
            for i, op in enumerate(operations):
                if op == 'clean':
                    df = processor.clean_data(df)
                elif op == 'analyze':
                    stats = processor.analyze_data(df)
                
                if progress_callback:
                    progress = 50 + (i + 1) * 40 // len(operations)
                    progress_callback(progress, f'执行操作: {op}')
            
            if progress_callback:
                progress_callback(100, '数据处理完成')
            
            return {
                'record_count': df.count(),
                'operations_completed': len(operations)
            }
    
    return task_func


def _create_model_training_task(params):
    """创建模型训练任务"""
    def task_func(progress_callback=None, **kwargs):
        file_path = params.get('file_path')
        model_type = params.get('model_type', 'random_forest')
        
        if progress_callback:
            progress_callback(0, '开始模型训练')
        
        # 加载数据
        with DataProcessor(use_pool=True) as processor:
            if progress_callback:
                progress_callback(10, '加载训练数据')
            
            df = processor.load_data(file_path)
            
            if progress_callback:
                progress_callback(30, '准备特征')
            
            # 训练模型
            trainer = ModelTrainer()
            
            if progress_callback:
                progress_callback(50, '训练模型中...')
            
            if model_type == 'random_forest':
                model, feature_pipeline = trainer.train_random_forest(df)
            elif model_type == 'logistic_regression':
                model, feature_pipeline = trainer.train_logistic_regression(df)
            else:
                raise ValueError(f'不支持的模型类型: {model_type}')
            
            if progress_callback:
                progress_callback(80, '保存模型')
            
            # 保存模型
            model_path = params.get('model_path', f'models/{model_type}_model')
            trainer.save_model(model, feature_pipeline, model_path)
            
            if progress_callback:
                progress_callback(100, '模型训练完成')
            
            return {
                'model_type': model_type,
                'model_path': model_path,
                'record_count': df.count()
            }
    
    return task_func


def _create_batch_prediction_task(params):
    """创建批量预测任务"""
    def task_func(progress_callback=None, **kwargs):
        file_path = params.get('file_path')
        model_path = params.get('model_path', 'models/random_forest_model')
        
        if progress_callback:
            progress_callback(0, '开始批量预测')
        
        # 加载数据
        with DataProcessor(use_pool=True) as processor:
            if progress_callback:
                progress_callback(20, '加载数据')
            
            df = processor.load_data(file_path)
            total_records = df.count()
            
            if progress_callback:
                progress_callback(40, '加载模型')
            
            # 加载模型并预测
            from spark_processing.model_predictor import ModelPredictor
            predictor = ModelPredictor()
            model = predictor.load_model(model_path)
            
            if progress_callback:
                progress_callback(60, '执行预测')
            
            predictions = predictor.predict_batch(model, df)
            
            if progress_callback:
                progress_callback(80, '保存结果')
            
            # 保存预测结果
            output_path = params.get('output_path', 'data/predictions')
            predictions.write.mode('overwrite').parquet(output_path)
            
            if progress_callback:
                progress_callback(100, '批量预测完成')
            
            return {
                'total_records': total_records,
                'output_path': output_path
            }
    
    return task_func