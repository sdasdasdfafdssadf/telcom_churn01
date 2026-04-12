from django.db import models
from django.contrib.auth.models import User
from datetime import datetime
import json


class ModelVersion(models.Model):
    """
    模型版本模型
    
    管理模型的不同版本，支持版本控制和回滚
    """
    
    # 模型状态
    STATUS_CHOICES = [
        ('DRAFT', '草稿'),
        ('TRAINING', '训练中'),
        ('COMPLETED', '已完成'),
        ('FAILED', '失败'),
        ('DEPRECATED', '已废弃'),
    ]
    
    # 模型类型
    MODEL_TYPES = [
        ('RANDOM_FOREST', '随机森林'),
        ('LOGISTIC_REGRESSION', '逻辑回归'),
        ('XGBOOST', 'XGBoost'),
        ('SVM', '支持向量机'),
        ('NEURAL_NETWORK', '神经网络'),
        ('OTHER', '其他'),
    ]
    
    id = models.AutoField(primary_key=True)
    name = models.CharField(max_length=200, verbose_name='模型名称')
    version = models.CharField(max_length=50, unique=True, verbose_name='版本号')
    model_type = models.CharField(max_length=50, choices=MODEL_TYPES, verbose_name='模型类型')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='DRAFT', verbose_name='状态')
    
    # 模型路径
    model_path = models.CharField(max_length=500, verbose_name='模型文件路径')
    pipeline_path = models.CharField(max_length=500, blank=True, verbose_name='特征工程Pipeline路径')
    local_cache_path = models.CharField(max_length=500, blank=True, verbose_name='本地缓存路径')
    hdfs_path = models.CharField(max_length=500, blank=True, verbose_name='HDFS存储路径')
    
    # 训练信息
    training_data_path = models.CharField(max_length=500, blank=True, verbose_name='训练数据路径')
    training_start_time = models.DateTimeField(null=True, blank=True, verbose_name='训练开始时间')
    training_end_time = models.DateTimeField(null=True, blank=True, verbose_name='训练结束时间')
    
    # 性能指标
    accuracy = models.FloatField(null=True, blank=True, verbose_name='准确率')
    precision = models.FloatField(null=True, blank=True, verbose_name='精确率')
    recall = models.FloatField(null=True, blank=True, verbose_name='召回率')
    f1_score = models.FloatField(null=True, blank=True, verbose_name='F1分数')
    auc = models.FloatField(null=True, blank=True, verbose_name='AUC值')
    
    # 配置信息
    hyperparameters = models.JSONField(default=dict, blank=True, verbose_name='超参数')
    feature_columns = models.JSONField(default=list, blank=True, verbose_name='特征列')
    target_column = models.CharField(max_length=100, blank=True, verbose_name='目标列')
    
    # 元数据
    description = models.TextField(blank=True, verbose_name='描述')
    tags = models.JSONField(default=list, blank=True, verbose_name='标签')
    is_default = models.BooleanField(default=False, verbose_name='是否默认模型')
    
    # 关联信息
    created_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, verbose_name='创建者')
    parent_version = models.ForeignKey('self', on_delete=models.SET_NULL, null=True, blank=True, verbose_name='父版本')
    
    # 时间戳
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    
    class Meta:
        db_table = 'model_versions'
        ordering = ['-created_at']
        verbose_name = '模型版本'
        verbose_name_plural = '模型版本'
        indexes = [
            models.Index(fields=['name', 'version']),
            models.Index(fields=['model_type', 'status']),
            models.Index(fields=['created_at']),
        ]
    
    def __str__(self):
        return f"{self.name} v{self.version}"
    
    def to_dict(self):
        """转换为字典"""
        return {
            'id': self.id,
            'name': self.name,
            'version': self.version,
            'model_type': self.model_type,
            'model_type_display': self.get_model_type_display(),
            'status': self.status,
            'status_display': self.get_status_display(),
            'model_path': self.model_path,
            'pipeline_path': self.pipeline_path,
            'local_cache_path': self.local_cache_path,
            'hdfs_path': self.hdfs_path,
            'training_data_path': self.training_data_path,
            'training_start_time': self.training_start_time.isoformat() if self.training_start_time else None,
            'training_end_time': self.training_end_time.isoformat() if self.training_end_time else None,
            'accuracy': self.accuracy,
            'precision': self.precision,
            'recall': self.recall,
            'f1_score': self.f1_score,
            'auc': self.auc,
            'hyperparameters': self.hyperparameters,
            'feature_columns': self.feature_columns,
            'target_column': self.target_column,
            'description': self.description,
            'tags': self.tags,
            'is_default': self.is_default,
            'created_by': self.created_by.username if self.created_by else None,
            'parent_version': self.parent_version.version if self.parent_version else None,
            'created_at': self.created_at.isoformat(),
            'updated_at': self.updated_at.isoformat(),
        }
    
    def get_training_duration(self):
        """获取训练时长（秒）"""
        if self.training_start_time and self.training_end_time:
            return (self.training_end_time - self.training_start_time).total_seconds()
        return None
    
    def set_as_default(self):
        """设置为默认模型"""
        # 取消其他版本的默认状态
        ModelVersion.objects.filter(name=self.name, is_default=True).exclude(id=self.id).update(is_default=False)
        # 设置当前版本为默认
        self.is_default = True
        self.save()
        return self
    
    def deprecate(self):
        """标记为已废弃"""
        self.status = 'DEPRECATED'
        if self.is_default:
            # 如果是默认模型，取消默认状态
            self.is_default = False
        self.save()
        return self


class ModelDeployment(models.Model):
    """
    模型部署记录
    
    记录模型的部署历史
    """
    
    DEPLOYMENT_STATUS = [
        ('PENDING', '待部署'),
        ('DEPLOYING', '部署中'),
        ('DEPLOYED', '已部署'),
        ('FAILED', '部署失败'),
        ('UNDEPLOYED', '已卸载'),
    ]
    
    id = models.AutoField(primary_key=True)
    model_version = models.ForeignKey(ModelVersion, on_delete=models.CASCADE, verbose_name='模型版本')
    deployment_name = models.CharField(max_length=200, verbose_name='部署名称')
    endpoint = models.CharField(max_length=500, blank=True, verbose_name='部署端点')
    status = models.CharField(max_length=20, choices=DEPLOYMENT_STATUS, default='PENDING', verbose_name='状态')
    environment = models.CharField(max_length=100, default='production', verbose_name='环境')
    
    # 部署配置
    replicas = models.IntegerField(default=1, verbose_name='副本数')
    resources = models.JSONField(default=dict, blank=True, verbose_name='资源配置')
    
    # 部署信息
    deployed_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, verbose_name='部署者')
    deployed_at = models.DateTimeField(auto_now_add=True, verbose_name='部署时间')
    undeployed_at = models.DateTimeField(null=True, blank=True, verbose_name='卸载时间')
    
    # 元数据
    description = models.TextField(blank=True, verbose_name='描述')
    
    class Meta:
        db_table = 'model_deployments'
        ordering = ['-deployed_at']
        verbose_name = '模型部署'
        verbose_name_plural = '模型部署'
    
    def __str__(self):
        return f"{self.deployment_name} - {self.model_version}"


class ModelPerformance(models.Model):
    """
    模型性能监控
    
    监控模型在生产环境中的性能
    """
    
    id = models.AutoField(primary_key=True)
    model_version = models.ForeignKey(ModelVersion, on_delete=models.CASCADE, verbose_name='模型版本')
    timestamp = models.DateTimeField(auto_now_add=True, verbose_name='时间戳')
    
    # 性能指标
    request_count = models.IntegerField(default=0, verbose_name='请求数')
    error_count = models.IntegerField(default=0, verbose_name='错误数')
    avg_response_time = models.FloatField(default=0, verbose_name='平均响应时间(ms)')
    
    # 模型指标
    accuracy = models.FloatField(null=True, blank=True, verbose_name='准确率')
    precision = models.FloatField(null=True, blank=True, verbose_name='精确率')
    recall = models.FloatField(null=True, blank=True, verbose_name='召回率')
    f1_score = models.FloatField(null=True, blank=True, verbose_name='F1分数')
    auc = models.FloatField(null=True, blank=True, verbose_name='AUC值')
    
    # 其他指标
    throughput = models.FloatField(default=0, verbose_name='吞吐量(RPS)')
    latency_p95 = models.FloatField(default=0, verbose_name='P95延迟(ms)')
    
    class Meta:
        db_table = 'model_performance'
        ordering = ['-timestamp']
        verbose_name = '模型性能'
        verbose_name_plural = '模型性能'
    
    def __str__(self):
        return f"{self.model_version} - {self.timestamp}"