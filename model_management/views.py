import json
import logging
from datetime import datetime
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.db.models import Q, Count
from django.core.paginator import Paginator
from django.db import transaction

from .models import ModelVersion, ModelDeployment, ModelPerformance
from spark_processing import ModelTrainer

logger = logging.getLogger(__name__)


@csrf_exempt
def list_models(request):
    """获取模型版本列表API"""
    if request.method == 'GET':
        try:
            # 获取查询参数
            page = int(request.GET.get('page', 1))
            page_size = int(request.GET.get('page_size', 20))
            name = request.GET.get('name')
            model_type = request.GET.get('model_type')
            status = request.GET.get('status')
            is_default = request.GET.get('is_default')
            search = request.GET.get('search')
            
            # 构建查询
            queryset = ModelVersion.objects.all()
            
            # 应用过滤
            if name:
                queryset = queryset.filter(name__icontains=name)
            
            if model_type:
                queryset = queryset.filter(model_type=model_type)
            
            if status:
                queryset = queryset.filter(status=status)
            
            if is_default is not None:
                queryset = queryset.filter(is_default=is_default.lower() == 'true')
            
            if search:
                queryset = queryset.filter(
                    Q(name__icontains=search) |
                    Q(version__icontains=search) |
                    Q(description__icontains=search)
                )
            
            # 排序
            queryset = queryset.order_by('-created_at')
            
            # 分页
            paginator = Paginator(queryset, page_size)
            page_obj = paginator.get_page(page)
            
            return JsonResponse({
                'status': 'success',
                'models': [model.to_dict() for model in page_obj.object_list],
                'pagination': {
                    'total': paginator.count,
                    'pages': paginator.num_pages,
                    'current_page': page,
                    'page_size': page_size
                }
            })
            
        except Exception as e:
            logger.error(f"获取模型列表失败: {e}")
            return JsonResponse({
                'status': 'error',
                'message': str(e)
            })
    
    return JsonResponse({'status': 'error', 'message': 'Method not allowed'})


@csrf_exempt
def get_model_detail(request, model_id):
    """获取模型版本详情API"""
    if request.method == 'GET':
        try:
            model = ModelVersion.objects.filter(id=model_id).first()
            
            if not model:
                return JsonResponse({
                    'status': 'error',
                    'message': '模型不存在'
                })
            
            # 获取相关的部署和性能数据
            deployments = ModelDeployment.objects.filter(model_version=model).order_by('-deployed_at')[:5]
            performance = ModelPerformance.objects.filter(model_version=model).order_by('-timestamp')[:5]
            
            return JsonResponse({
                'status': 'success',
                'model': model.to_dict(),
                'deployments': [{
                    'id': d.id,
                    'deployment_name': d.deployment_name,
                    'status': d.status,
                    'deployed_at': d.deployed_at.isoformat() if d.deployed_at else None
                } for d in deployments],
                'performance': [{
                    'id': p.id,
                    'timestamp': p.timestamp.isoformat(),
                    'accuracy': p.accuracy,
                    'request_count': p.request_count,
                    'avg_response_time': p.avg_response_time
                } for p in performance]
            })
            
        except Exception as e:
            logger.error(f"获取模型详情失败: {e}")
            return JsonResponse({
                'status': 'error',
                'message': str(e)
            })
    
    return JsonResponse({'status': 'error', 'message': 'Method not allowed'})


@csrf_exempt
def create_model(request):
    """创建模型版本API"""
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            
            # 验证必填字段
            required_fields = ['name', 'version', 'model_type', 'model_path']
            for field in required_fields:
                if field not in data:
                    return JsonResponse({
                        'status': 'error',
                        'message': f'缺少必填字段: {field}'
                    })
            
            # 检查版本号是否已存在
            if ModelVersion.objects.filter(version=data['version']).exists():
                return JsonResponse({
                    'status': 'error',
                    'message': '版本号已存在'
                })
            
            # 创建模型版本
            model = ModelVersion.objects.create(
                name=data['name'],
                version=data['version'],
                model_type=data['model_type'],
                model_path=data['model_path'],
                pipeline_path=data.get('pipeline_path', ''),
                training_data_path=data.get('training_data_path', ''),
                hyperparameters=data.get('hyperparameters', {}),
                feature_columns=data.get('feature_columns', []),
                target_column=data.get('target_column', ''),
                description=data.get('description', ''),
                tags=data.get('tags', []),
                created_by=request.user if request.user.is_authenticated else None,
                parent_version=ModelVersion.objects.filter(id=data.get('parent_version')).first() if data.get('parent_version') else None
            )
            
            return JsonResponse({
                'status': 'success',
                'model': model.to_dict(),
                'message': '模型版本创建成功'
            })
            
        except Exception as e:
            logger.error(f"创建模型失败: {e}")
            return JsonResponse({
                'status': 'error',
                'message': str(e)
            })
    
    return JsonResponse({'status': 'error', 'message': 'Method not allowed'})


@csrf_exempt
def update_model(request, model_id):
    """更新模型版本API"""
    if request.method == 'PUT':
        try:
            data = json.loads(request.body)
            model = ModelVersion.objects.filter(id=model_id).first()
            
            if not model:
                return JsonResponse({
                    'status': 'error',
                    'message': '模型不存在'
                })
            
            # 更新字段
            update_fields = [
                'name', 'model_type', 'model_path', 'pipeline_path',
                'training_data_path', 'hyperparameters', 'feature_columns',
                'target_column', 'description', 'tags'
            ]
            
            for field in update_fields:
                if field in data:
                    setattr(model, field, data[field])
            
            model.save()
            
            return JsonResponse({
                'status': 'success',
                'model': model.to_dict(),
                'message': '模型版本更新成功'
            })
            
        except Exception as e:
            logger.error(f"更新模型失败: {e}")
            return JsonResponse({
                'status': 'error',
                'message': str(e)
            })
    
    return JsonResponse({'status': 'error', 'message': 'Method not allowed'})


@csrf_exempt
def delete_model(request, model_id):
    """删除模型版本API"""
    if request.method == 'DELETE':
        try:
            model = ModelVersion.objects.filter(id=model_id).first()
            
            if not model:
                return JsonResponse({
                    'status': 'error',
                    'message': '模型不存在'
                })
            
            # 检查是否有部署
            if ModelDeployment.objects.filter(model_version=model).exists():
                return JsonResponse({
                    'status': 'error',
                    'message': '该模型已部署，无法删除'
                })
            
            model.delete()
            
            return JsonResponse({
                'status': 'success',
                'message': '模型版本删除成功'
            })
            
        except Exception as e:
            logger.error(f"删除模型失败: {e}")
            return JsonResponse({
                'status': 'error',
                'message': str(e)
            })
    
    return JsonResponse({'status': 'error', 'message': 'Method not allowed'})


@csrf_exempt
def set_default_model(request, model_id):
    """设置默认模型API"""
    if request.method == 'POST':
        try:
            model = ModelVersion.objects.filter(id=model_id).first()
            
            if not model:
                return JsonResponse({
                    'status': 'error',
                    'message': '模型不存在'
                })
            
            # 设置为默认模型
            model.set_as_default()
            
            return JsonResponse({
                'status': 'success',
                'model': model.to_dict(),
                'message': '模型已设置为默认'
            })
            
        except Exception as e:
            logger.error(f"设置默认模型失败: {e}")
            return JsonResponse({
                'status': 'error',
                'message': str(e)
            })
    
    return JsonResponse({'status': 'error', 'message': 'Method not allowed'})


@csrf_exempt
def deprecate_model(request, model_id):
    """标记模型为已废弃API"""
    if request.method == 'POST':
        try:
            model = ModelVersion.objects.filter(id=model_id).first()
            
            if not model:
                return JsonResponse({
                    'status': 'error',
                    'message': '模型不存在'
                })
            
            # 标记为已废弃
            model.deprecate()
            
            return JsonResponse({
                'status': 'success',
                'model': model.to_dict(),
                'message': '模型已标记为已废弃'
            })
            
        except Exception as e:
            logger.error(f"标记模型为已废弃失败: {e}")
            return JsonResponse({
                'status': 'error',
                'message': str(e)
            })
    
    return JsonResponse({'status': 'error', 'message': 'Method not allowed'})


@csrf_exempt
def list_deployments(request):
    """获取模型部署列表API"""
    if request.method == 'GET':
        try:
            # 获取查询参数
            page = int(request.GET.get('page', 1))
            page_size = int(request.GET.get('page_size', 20))
            model_id = request.GET.get('model_id')
            status = request.GET.get('status')
            environment = request.GET.get('environment')
            
            # 构建查询
            queryset = ModelDeployment.objects.all()
            
            # 应用过滤
            if model_id:
                queryset = queryset.filter(model_version_id=model_id)
            
            if status:
                queryset = queryset.filter(status=status)
            
            if environment:
                queryset = queryset.filter(environment=environment)
            
            # 排序
            queryset = queryset.order_by('-deployed_at')
            
            # 分页
            paginator = Paginator(queryset, page_size)
            page_obj = paginator.get_page(page)
            
            return JsonResponse({
                'status': 'success',
                'deployments': [{
                    'id': d.id,
                    'model_version': d.model_version.to_dict() if d.model_version else None,
                    'deployment_name': d.deployment_name,
                    'endpoint': d.endpoint,
                    'status': d.status,
                    'environment': d.environment,
                    'deployed_by': d.deployed_by.username if d.deployed_by else None,
                    'deployed_at': d.deployed_at.isoformat() if d.deployed_at else None,
                    'undeployed_at': d.undeployed_at.isoformat() if d.undeployed_at else None
                } for d in page_obj.object_list],
                'pagination': {
                    'total': paginator.count,
                    'pages': paginator.num_pages,
                    'current_page': page,
                    'page_size': page_size
                }
            })
            
        except Exception as e:
            logger.error(f"获取部署列表失败: {e}")
            return JsonResponse({
                'status': 'error',
                'message': str(e)
            })
    
    return JsonResponse({'status': 'error', 'message': 'Method not allowed'})


@csrf_exempt
def get_model_statistics(request):
    """获取模型统计信息API"""
    if request.method == 'GET':
        try:
            # 基础统计
            total_models = ModelVersion.objects.count()
            active_models = ModelVersion.objects.filter(status='COMPLETED').count()
            default_models = ModelVersion.objects.filter(is_default=True).count()
            
            # 按模型类型统计
            type_stats = ModelVersion.objects.values('model_type').annotate(
                count=Count('id')
            ).order_by('-count')
            
            # 按状态统计
            status_stats = ModelVersion.objects.values('status').annotate(
                count=Count('id')
            ).order_by('-count')
            
            # 最近创建的模型
            recent_models = ModelVersion.objects.order_by('-created_at')[:10]
            
            return JsonResponse({
                'status': 'success',
                'statistics': {
                    'total_models': total_models,
                    'active_models': active_models,
                    'default_models': default_models,
                    'type_stats': list(type_stats),
                    'status_stats': list(status_stats),
                    'recent_models': [model.to_dict() for model in recent_models]
                }
            })
            
        except Exception as e:
            logger.error(f"获取模型统计失败: {e}")
            return JsonResponse({
                'status': 'error',
                'message': str(e)
            })
    
    return JsonResponse({'status': 'error', 'message': 'Method not allowed'})


@csrf_exempt
def get_filter_options(request):
    """获取过滤选项API"""
    if request.method == 'GET':
        try:
            # 获取所有模型类型
            model_types = ModelVersion.MODEL_TYPES
            
            # 获取所有状态
            statuses = ModelVersion.STATUS_CHOICES
            
            # 获取所有环境
            environments = ModelDeployment.objects.values_list('environment', flat=True).distinct()
            
            return JsonResponse({
                'status': 'success',
                'options': {
                    'model_types': [{'value': m[0], 'label': m[1]} for m in model_types],
                    'statuses': [{'value': s[0], 'label': s[1]} for s in statuses],
                    'environments': list(environments)
                }
            })
            
        except Exception as e:
            logger.error(f"获取过滤选项失败: {e}")
            return JsonResponse({
                'status': 'error',
                'message': str(e)
            })
    
    return JsonResponse({'status': 'error', 'message': 'Method not allowed'})


@csrf_exempt
def train_model(request):
    """在线训练模型API"""
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            
            # 验证必填字段
            required_fields = ['name', 'version', 'model_type', 'training_data_path']
            for field in required_fields:
                if field not in data:
                    return JsonResponse({
                        'status': 'error',
                        'message': f'缺少必填字段: {field}'
                    })
            
            # 检查版本号是否已存在
            if ModelVersion.objects.filter(version=data['version']).exists():
                return JsonResponse({
                    'status': 'error',
                    'message': '版本号已存在'
                })
            
            # 创建模型版本记录（训练中状态）
            model_version = ModelVersion.objects.create(
                name=data['name'],
                version=data['version'],
                model_type=data['model_type'],
                status='TRAINING',
                training_data_path=data['training_data_path'],
                hyperparameters=data.get('hyperparameters', {}),
                feature_columns=data.get('feature_columns', []),
                target_column=data.get('target_column', 'Churn'),
                description=data.get('description', ''),
                tags=data.get('tags', []),
                created_by=request.user if request.user.is_authenticated else None,
                parent_version=ModelVersion.objects.filter(id=data.get('parent_version')).first() if data.get('parent_version') else None
            )
            
            # 开始训练
            trainer = ModelTrainer()
            
            # 从HDFS加载数据
            df = trainer.load_data_from_hdfs(data['training_data_path'])
            
            # 训练模型
            model_type_map = {
                'RANDOM_FOREST': 'random_forest',
                'LOGISTIC_REGRESSION': 'logistic_regression',
                'SVM': 'svm',
                'XGBOOST': 'xgboost',
                'LIGHTGBM': 'lightgbm'
            }
            
            model_type = model_type_map.get(data['model_type'], 'random_forest')
            
            # 生成模型保存路径
            import os
            from spark_processing.spark_config import get_spark_config
            config = get_spark_config()
            hdfs_config = config.get_hdfs_config()
            
            model_path = f"models/{data['name']}_{data['version']}"
            hdfs_path = f"{hdfs_config['namenode']}{hdfs_config['model_path']}/{data['name']}_{data['version']}"
            
            # 训练并保存模型
            model, feature_pipeline = trainer.train_and_save_model(
                df=df,
                model_type=model_type,
                model_path=model_path,
                hdfs_path=hdfs_path
            )
            
            # 评估模型
            auc = trainer.evaluate_model(model, df, feature_pipeline)
            
            # 更新模型版本记录
            model_version.status = 'COMPLETED'
            model_version.model_path = model_path
            model_version.pipeline_path = f"{model_path}_pipeline"
            model_version.local_cache_path = model_path
            model_version.hdfs_path = hdfs_path
            model_version.auc = auc
            model_version.training_end_time = datetime.now()
            model_version.save()
            
            return JsonResponse({
                'status': 'success',
                'model': model_version.to_dict(),
                'message': '模型训练成功',
                'performance': {
                    'auc': auc
                }
            })
            
        except Exception as e:
            logger.error(f"训练模型失败: {e}")
            # 更新模型状态为失败
            if 'model_version' in locals():
                model_version.status = 'FAILED'
                model_version.save()
            return JsonResponse({
                'status': 'error',
                'message': str(e)
            })
    
    return JsonResponse({'status': 'error', 'message': 'Method not allowed'})


@csrf_exempt
def train_model_async(request):
    """异步在线训练模型API"""
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            
            # 验证必填字段
            required_fields = ['name', 'version', 'model_type', 'training_data_path']
            for field in required_fields:
                if field not in data:
                    return JsonResponse({
                        'status': 'error',
                        'message': f'缺少必填字段: {field}'
                    })
            
            # 检查版本号是否已存在
            if ModelVersion.objects.filter(version=data['version']).exists():
                return JsonResponse({
                    'status': 'error',
                    'message': '版本号已存在'
                })
            
            # 创建模型版本记录（训练中状态）
            model_version = ModelVersion.objects.create(
                name=data['name'],
                version=data['version'],
                model_type=data['model_type'],
                status='TRAINING',
                training_data_path=data['training_data_path'],
                hyperparameters=data.get('hyperparameters', {}),
                feature_columns=data.get('feature_columns', []),
                target_column=data.get('target_column', 'Churn'),
                description=data.get('description', ''),
                tags=data.get('tags', []),
                created_by=request.user if request.user.is_authenticated else None,
                parent_version=ModelVersion.objects.filter(id=data.get('parent_version')).first() if data.get('parent_version') else None
            )
            
            # 异步训练模型
            import threading
            
            def train_model_thread():
                try:
                    trainer = ModelTrainer()
                    
                    # 从HDFS加载数据
                    df = trainer.load_data_from_hdfs(data['training_data_path'])
                    
                    # 训练模型
                    model_type_map = {
                        'RANDOM_FOREST': 'random_forest',
                        'LOGISTIC_REGRESSION': 'logistic_regression',
                        'SVM': 'svm',
                        'XGBOOST': 'xgboost',
                        'LIGHTGBM': 'lightgbm'
                    }
                    
                    model_type = model_type_map.get(data['model_type'], 'random_forest')
                    
                    # 生成模型保存路径
                    from spark_processing.spark_config import get_spark_config
                    config = get_spark_config()
                    hdfs_config = config.get_hdfs_config()
                    
                    model_path = f"models/{data['name']}_{data['version']}"
                    hdfs_path = f"{hdfs_config['namenode']}{hdfs_config['model_path']}/{data['name']}_{data['version']}"
                    
                    # 训练并保存模型
                    model, feature_pipeline = trainer.train_and_save_model(
                        df=df,
                        model_type=model_type,
                        model_path=model_path,
                        hdfs_path=hdfs_path
                    )
                    
                    # 评估模型
                    auc = trainer.evaluate_model(model, df, feature_pipeline)
                    
                    # 更新模型版本记录
                    model_version.status = 'COMPLETED'
                    model_version.model_path = model_path
                    model_version.pipeline_path = f"{model_path}_pipeline"
                    model_version.local_cache_path = model_path
                    model_version.hdfs_path = hdfs_path
                    model_version.auc = auc
                    model_version.training_end_time = datetime.now()
                    model_version.save()
                    
                    logger.info(f"模型训练成功: {data['name']} v{data['version']}")
                except Exception as e:
                    logger.error(f"训练模型失败: {e}")
                    # 更新模型状态为失败
                    model_version.status = 'FAILED'
                    model_version.save()
            
            # 启动训练线程
            thread = threading.Thread(target=train_model_thread)
            thread.daemon = True
            thread.start()
            
            return JsonResponse({
                'status': 'success',
                'model': model_version.to_dict(),
                'message': '模型训练已开始，将在后台执行',
                'task_id': model_version.id
            })
            
        except Exception as e:
            logger.error(f"启动模型训练失败: {e}")
            return JsonResponse({
                'status': 'error',
                'message': str(e)
            })
    
    return JsonResponse({'status': 'error', 'message': 'Method not allowed'})


@csrf_exempt
def get_training_status(request, model_id):
    """获取模型训练状态API"""
    if request.method == 'GET':
        try:
            model = ModelVersion.objects.filter(id=model_id).first()
            
            if not model:
                return JsonResponse({
                    'status': 'error',
                    'message': '模型不存在'
                })
            
            return JsonResponse({
                'status': 'success',
                'model': model.to_dict(),
                'training_status': model.status
            })
            
        except Exception as e:
            logger.error(f"获取训练状态失败: {e}")
            return JsonResponse({
                'status': 'error',
                'message': str(e)
            })
    
    return JsonResponse({'status': 'error', 'message': 'Method not allowed'})