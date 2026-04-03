from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone

class Notification(models.Model):
    """通知模型"""
    
    # 通知类型
    NOTIFICATION_TYPES = (
        ('info', '信息'),
        ('warning', '警告'),
        ('error', '错误'),
        ('success', '成功'),
    )
    
    # 通知来源
    SOURCE_TYPES = (
        ('system', '系统'),
        ('model', '模型'),
        ('data', '数据'),
        ('user', '用户'),
    )
    
    title = models.CharField(max_length=255, verbose_name='通知标题')
    message = models.TextField(verbose_name='通知内容')
    notification_type = models.CharField(max_length=20, choices=NOTIFICATION_TYPES, default='info', verbose_name='通知类型')
    source = models.CharField(max_length=20, choices=SOURCE_TYPES, default='system', verbose_name='通知来源')
    user = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, verbose_name='接收用户')
    is_read = models.BooleanField(default=False, verbose_name='是否已读')
    created_at = models.DateTimeField(default=timezone.now, verbose_name='创建时间')
    read_at = models.DateTimeField(null=True, blank=True, verbose_name='读取时间')
    
    class Meta:
        verbose_name = '通知'
        verbose_name_plural = '通知'
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.title} ({self.get_notification_type_display()})"
    
    def mark_as_read(self):
        """标记为已读"""
        if not self.is_read:
            self.is_read = True
            self.read_at = timezone.now()
            self.save()
    
    @classmethod
    def create_notification(cls, title, message, notification_type='info', source='system', user=None):
        """创建通知"""
        notification = cls(
            title=title,
            message=message,
            notification_type=notification_type,
            source=source,
            user=user
        )
        notification.save()
        return notification
