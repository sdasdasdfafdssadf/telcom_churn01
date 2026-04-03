from django.db import models
from django.contrib.auth.models import User
import json


class AuditLog(models.Model):
    """
    审计日志模型
    
    记录用户的所有操作
    """
    
    # 操作类型枚举
    ACTION_TYPES = [
        ('CREATE', '创建'),
        ('UPDATE', '更新'),
        ('DELETE', '删除'),
        ('VIEW', '查看'),
        ('LOGIN', '登录'),
        ('LOGOUT', '登出'),
        ('EXPORT', '导出'),
        ('IMPORT', '导入'),
        ('PREDICT', '预测'),
        ('TRAIN', '训练'),
        ('OTHER', '其他'),
    ]
    
    # 操作对象类型
    TARGET_TYPES = [
        ('USER', '用户'),
        ('DATA', '数据'),
        ('MODEL', '模型'),
        ('PREDICTION', '预测'),
        ('SYSTEM', '系统'),
        ('OTHER', '其他'),
    ]
    
    id = models.AutoField(primary_key=True)
    user = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, verbose_name='用户')
    username = models.CharField(max_length=150, verbose_name='用户名', default='anonymous')
    action = models.CharField(max_length=20, choices=ACTION_TYPES, verbose_name='操作类型')
    target_type = models.CharField(max_length=20, choices=TARGET_TYPES, verbose_name='对象类型')
    target_id = models.CharField(max_length=100, blank=True, verbose_name='对象ID')
    target_name = models.CharField(max_length=200, blank=True, verbose_name='对象名称')
    description = models.TextField(blank=True, verbose_name='操作描述')
    details = models.JSONField(default=dict, blank=True, verbose_name='详细信息')
    ip_address = models.GenericIPAddressField(null=True, blank=True, verbose_name='IP地址')
    user_agent = models.TextField(blank=True, verbose_name='用户代理')
    request_path = models.CharField(max_length=500, blank=True, verbose_name='请求路径')
    request_method = models.CharField(max_length=10, blank=True, verbose_name='请求方法')
    response_status = models.IntegerField(null=True, blank=True, verbose_name='响应状态码')
    execution_time = models.FloatField(null=True, blank=True, verbose_name='执行时间(秒)')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    
    class Meta:
        db_table = 'audit_logs'
        ordering = ['-created_at']
        verbose_name = '审计日志'
        verbose_name_plural = '审计日志'
        indexes = [
            models.Index(fields=['user', 'created_at']),
            models.Index(fields=['action', 'created_at']),
            models.Index(fields=['target_type', 'created_at']),
        ]
    
    def __str__(self):
        return f"{self.username} - {self.get_action_display()} - {self.created_at}"
    
    def to_dict(self):
        """转换为字典"""
        return {
            'id': self.id,
            'username': self.username,
            'action': self.action,
            'action_display': self.get_action_display(),
            'target_type': self.target_type,
            'target_type_display': self.get_target_type_display(),
            'target_id': self.target_id,
            'target_name': self.target_name,
            'description': self.description,
            'details': self.details,
            'ip_address': self.ip_address,
            'request_path': self.request_path,
            'request_method': self.request_method,
            'response_status': self.response_status,
            'execution_time': self.execution_time,
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }


class AuditLogConfig(models.Model):
    """
    审计日志配置
    
    配置哪些操作需要记录
    """
    
    id = models.AutoField(primary_key=True)
    name = models.CharField(max_length=100, unique=True, verbose_name='配置名称')
    enabled = models.BooleanField(default=True, verbose_name='是否启用')
    log_actions = models.JSONField(default=list, verbose_name='记录的操作类型')
    log_target_types = models.JSONField(default=list, verbose_name='记录的对象类型')
    exclude_paths = models.JSONField(default=list, verbose_name='排除的路径')
    exclude_users = models.JSONField(default=list, verbose_name='排除的用户')
    retention_days = models.IntegerField(default=90, verbose_name='保留天数')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    
    class Meta:
        db_table = 'audit_log_configs'
        verbose_name = '审计日志配置'
        verbose_name_plural = '审计日志配置'
    
    def __str__(self):
        return self.name