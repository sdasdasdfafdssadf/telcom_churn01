import time
import logging
from django.utils.deprecation import MiddlewareMixin
from .models import AuditLog, AuditLogConfig

logger = logging.getLogger(__name__)


class AuditLogMiddleware(MiddlewareMixin):
    """
    审计日志中间件
    
    自动记录所有请求的操作日志
    """
    
    def __init__(self, get_response=None):
        super().__init__(get_response)
        self.config = None
        self._load_config()
    
    def _load_config(self):
        """加载配置"""
        try:
            self.config = AuditLogConfig.objects.filter(enabled=True).first()
        except Exception as e:
            logger.error(f"加载审计日志配置失败: {e}")
            self.config = None
    
    def _should_log(self, request, response=None):
        """判断是否应该记录日志"""
        if not self.config:
            return True
        
        # 检查路径排除
        path = request.path
        for exclude_path in self.config.exclude_paths:
            if path.startswith(exclude_path):
                return False
        
        # 检查用户排除
        if request.user and request.user.username in self.config.exclude_users:
            return False
        
        # 检查响应状态
        if response and response.status_code >= 500:
            return True  # 总是记录服务器错误
        
        return True
    
    def _get_action_type(self, request):
        """根据请求方法确定操作类型"""
        method = request.method
        path = request.path
        
        # 根据路径判断操作类型
        if '/login' in path:
            return 'LOGIN'
        elif '/logout' in path:
            return 'LOGOUT'
        elif '/export' in path:
            return 'EXPORT'
        elif '/import' in path:
            return 'IMPORT'
        elif '/predict' in path:
            return 'PREDICT'
        elif '/train' in path:
            return 'TRAIN'
        
        # 根据HTTP方法判断
        if method == 'POST':
            return 'CREATE'
        elif method in ['PUT', 'PATCH']:
            return 'UPDATE'
        elif method == 'DELETE':
            return 'DELETE'
        elif method == 'GET':
            return 'VIEW'
        else:
            return 'OTHER'
    
    def _get_target_type(self, request):
        """根据路径确定对象类型"""
        path = request.path
        
        if '/user' in path or '/users' in path:
            return 'USER'
        elif '/data' in path or '/upload' in path:
            return 'DATA'
        elif '/model' in path:
            return 'MODEL'
        elif '/predict' in path:
            return 'PREDICTION'
        elif '/system' in path or '/config' in path:
            return 'SYSTEM'
        else:
            return 'OTHER'
    
    def _get_client_ip(self, request):
        """获取客户端IP地址"""
        x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
        if x_forwarded_for:
            ip = x_forwarded_for.split(',')[0].strip()
        else:
            ip = request.META.get('REMOTE_ADDR')
        return ip
    
    def process_request(self, request):
        """处理请求"""
        # 记录请求开始时间
        request._audit_log_start_time = time.time()
        return None
    
    def process_response(self, request, response):
        """处理响应"""
        try:
            # 检查是否应该记录
            if not self._should_log(request, response):
                return response
            
            # 计算执行时间
            start_time = getattr(request, '_audit_log_start_time', None)
            execution_time = None
            if start_time:
                execution_time = time.time() - start_time
            
            # 获取用户信息
            user = request.user if hasattr(request, 'user') and request.user.is_authenticated else None
            username = user.username if user else 'anonymous'
            
            # 确定操作类型和对象类型
            action = self._get_action_type(request)
            target_type = self._get_target_type(request)
            
            # 获取目标ID（从URL参数或请求体）
            target_id = ''
            if hasattr(request, 'resolver_match') and request.resolver_match:
                kwargs = request.resolver_match.kwargs
                if 'pk' in kwargs:
                    target_id = str(kwargs['pk'])
                elif 'id' in kwargs:
                    target_id = str(kwargs['id'])
            
            # 获取详细信息（从请求体）
            details = {}
            if request.method in ['POST', 'PUT', 'PATCH']:
                try:
                    if hasattr(request, 'data'):
                        details['request_data'] = request.data
                    elif hasattr(request, 'body'):
                        import json
                        body = request.body.decode('utf-8')
                        if len(body) > 10000:  # 限制大小
                            details['request_data'] = '数据过大'
                        elif body:
                            details['request_data'] = json.loads(body)
                except json.JSONDecodeError:
                    details['request_data'] = '无效JSON'
                except Exception as e:
                    details['request_data'] = f'解析错误: {str(e)}'
            
            # 创建审计日志
            audit_log = AuditLog.objects.create(
                user=user,
                username=username,
                action=action,
                target_type=target_type,
                target_id=target_id,
                target_name='',  # 可以后续补充
                description=f"{username} 执行了 {action} 操作",
                details=details,
                ip_address=self._get_client_ip(request),
                user_agent=request.META.get('HTTP_USER_AGENT', ''),
                request_path=request.path,
                request_method=request.method,
                response_status=response.status_code,
                execution_time=execution_time
            )
            
            logger.debug(f"审计日志已创建: {audit_log.id}")
            
        except Exception as e:
            logger.error(f"创建审计日志失败: {e}")
        
        return response


class AuditLogDecorator:
    """
    审计日志装饰器
    
    用于手动记录特定操作
    
    使用示例:
    @audit_log(action='CREATE', target_type='USER', description='创建用户')
    def create_user(request):
        # ...
        pass
    """
    
    def __init__(self, action='OTHER', target_type='OTHER', description=''):
        self.action = action
        self.target_type = target_type
        self.description = description
    
    def __call__(self, func):
        def wrapper(request, *args, **kwargs):
            start_time = time.time()
            result = None
            error = None
            
            try:
                result = func(request, *args, **kwargs)
                return result
            except Exception as e:
                error = str(e)
                raise
            finally:
                try:
                    execution_time = time.time() - start_time
                    
                    user = request.user if hasattr(request, 'user') and request.user.is_authenticated else None
                    username = user.username if user else 'anonymous'
                    
                    # 获取IP地址
                    x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
                    ip = x_forwarded_for.split(',')[0].strip() if x_forwarded_for else request.META.get('REMOTE_ADDR')
                    
                    # 获取目标ID
                    target_id = kwargs.get('pk', kwargs.get('id', ''))
                    
                    AuditLog.objects.create(
                        user=user,
                        username=username,
                        action=self.action,
                        target_type=self.target_type,
                        target_id=str(target_id) if target_id else '',
                        description=self.description or f"{username} 执行了 {self.action} 操作",
                        details={
                            'args': args,
                            'kwargs': {k: v for k, v in kwargs.items() if k not in ['pk', 'id']},
                            'error': error
                        },
                        ip_address=ip,
                        user_agent=request.META.get('HTTP_USER_AGENT', ''),
                        request_path=request.path,
                        request_method=request.method,
                        response_status=200 if error is None else 500,
                        execution_time=execution_time
                    )
                except Exception as e:
                    logger.error(f"审计日志装饰器记录失败: {e}")
        
        return wrapper


# 便捷函数
def log_action(user, action, target_type, target_id='', target_name='', 
               description='', details=None, request=None):
    """
    手动记录操作日志
    
    Args:
        user: 用户对象或用户名
        action: 操作类型
        target_type: 对象类型
        target_id: 对象ID
        target_name: 对象名称
        description: 操作描述
        details: 详细信息
        request: HTTP请求对象
    """
    try:
        if isinstance(user, str):
            username = user
            user_obj = None
        else:
            username = user.username if user else 'anonymous'
            user_obj = user
        
        ip_address = None
        user_agent = ''
        request_path = ''
        request_method = ''
        
        if request:
            x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
            ip_address = x_forwarded_for.split(',')[0].strip() if x_forwarded_for else request.META.get('REMOTE_ADDR')
            user_agent = request.META.get('HTTP_USER_AGENT', '')
            request_path = request.path
            request_method = request.method
        
        audit_log = AuditLog.objects.create(
            user=user_obj,
            username=username,
            action=action,
            target_type=target_type,
            target_id=str(target_id) if target_id else '',
            target_name=target_name,
            description=description or f"{username} 执行了 {action} 操作",
            details=details or {},
            ip_address=ip_address,
            user_agent=user_agent,
            request_path=request_path,
            request_method=request_method
        )
        
        logger.debug(f"手动审计日志已创建: {audit_log.id}")
        return audit_log
        
    except Exception as e:
        logger.error(f"手动记录审计日志失败: {e}")
        return None