import json
import logging
from datetime import datetime, timedelta
from django.http import JsonResponse, HttpResponse
from django.views.decorators.csrf import csrf_exempt
from django.db.models import Q, Count
from django.core.paginator import Paginator
import csv
import io

from .models import AuditLog, AuditLogConfig
from .middleware import log_action

logger = logging.getLogger(__name__)


@csrf_exempt
def list_logs(request):
    """获取审计日志列表API"""
    if request.method == 'GET':
        try:
            # 获取查询参数
            page = int(request.GET.get('page', 1))
            page_size = int(request.GET.get('page_size', 20))
            action = request.GET.get('action')
            target_type = request.GET.get('target_type')
            username = request.GET.get('username')
            start_date = request.GET.get('start_date')
            end_date = request.GET.get('end_date')
            search = request.GET.get('search')
            
            # 构建查询
            queryset = AuditLog.objects.all()
            
            # 应用过滤
            if action:
                queryset = queryset.filter(action=action)
            
            if target_type:
                queryset = queryset.filter(target_type=target_type)
            
            if username:
                queryset = queryset.filter(username__icontains=username)
            
            if start_date:
                start_datetime = datetime.strptime(start_date, '%Y-%m-%d')
                queryset = queryset.filter(created_at__gte=start_datetime)
            
            if end_date:
                end_datetime = datetime.strptime(end_date, '%Y-%m-%d') + timedelta(days=1)
                queryset = queryset.filter(created_at__lt=end_datetime)
            
            if search:
                queryset = queryset.filter(
                    Q(description__icontains=search) |
                    Q(target_name__icontains=search) |
                    Q(details__icontains=search)
                )
            
            # 排序
            queryset = queryset.order_by('-created_at')
            
            # 分页
            paginator = Paginator(queryset, page_size)
            page_obj = paginator.get_page(page)
            
            return JsonResponse({
                'status': 'success',
                'logs': [log.to_dict() for log in page_obj.object_list],
                'pagination': {
                    'total': paginator.count,
                    'pages': paginator.num_pages,
                    'current_page': page,
                    'page_size': page_size
                }
            })
            
        except Exception as e:
            logger.error(f"获取审计日志列表失败: {e}")
            return JsonResponse({
                'status': 'error',
                'message': str(e)
            })
    
    return JsonResponse({'status': 'error', 'message': 'Method not allowed'})


@csrf_exempt
def get_log_detail(request, log_id):
    """获取审计日志详情API"""
    if request.method == 'GET':
        try:
            log = AuditLog.objects.filter(id=log_id).first()
            
            if not log:
                return JsonResponse({
                    'status': 'error',
                    'message': '日志不存在'
                })
            
            return JsonResponse({
                'status': 'success',
                'log': log.to_dict()
            })
            
        except Exception as e:
            logger.error(f"获取审计日志详情失败: {e}")
            return JsonResponse({
                'status': 'error',
                'message': str(e)
            })
    
    return JsonResponse({'status': 'error', 'message': 'Method not allowed'})


@csrf_exempt
def get_log_statistics(request):
    """获取审计日志统计信息API"""
    if request.method == 'GET':
        try:
            # 获取时间范围
            days = int(request.GET.get('days', 7))
            start_date = datetime.now() - timedelta(days=days)
            
            # 基础统计
            total_logs = AuditLog.objects.filter(created_at__gte=start_date).count()
            
            # 按操作类型统计
            action_stats = AuditLog.objects.filter(
                created_at__gte=start_date
            ).values('action').annotate(
                count=Count('id')
            ).order_by('-count')
            
            # 按对象类型统计
            target_stats = AuditLog.objects.filter(
                created_at__gte=start_date
            ).values('target_type').annotate(
                count=Count('id')
            ).order_by('-count')
            
            # 按用户统计（Top 10）
            user_stats = AuditLog.objects.filter(
                created_at__gte=start_date
            ).values('username').annotate(
                count=Count('id')
            ).order_by('-count')[:10]
            
            # 按日期统计
            daily_stats = []
            for i in range(days):
                date = start_date + timedelta(days=i)
                next_date = date + timedelta(days=1)
                count = AuditLog.objects.filter(
                    created_at__gte=date,
                    created_at__lt=next_date
                ).count()
                daily_stats.append({
                    'date': date.strftime('%Y-%m-%d'),
                    'count': count
                })
            
            return JsonResponse({
                'status': 'success',
                'statistics': {
                    'total_logs': total_logs,
                    'days': days,
                    'action_stats': list(action_stats),
                    'target_stats': list(target_stats),
                    'user_stats': list(user_stats),
                    'daily_stats': daily_stats
                }
            })
            
        except Exception as e:
            logger.error(f"获取审计日志统计失败: {e}")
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
            # 获取所有操作类型
            actions = AuditLog.ACTION_TYPES
            
            # 获取所有对象类型
            target_types = AuditLog.TARGET_TYPES
            
            # 获取所有用户名（最近30天）
            recent_users = AuditLog.objects.filter(
                created_at__gte=datetime.now() - timedelta(days=30)
            ).values_list('username', flat=True).distinct()
            
            return JsonResponse({
                'status': 'success',
                'options': {
                    'actions': [{'value': a[0], 'label': a[1]} for a in actions],
                    'target_types': [{'value': t[0], 'label': t[1]} for t in target_types],
                    'users': list(recent_users)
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
def export_logs(request):
    """导出审计日志API"""
    if request.method == 'GET':
        try:
            # 获取查询参数
            action = request.GET.get('action')
            target_type = request.GET.get('target_type')
            username = request.GET.get('username')
            start_date = request.GET.get('start_date')
            end_date = request.GET.get('end_date')
            
            # 构建查询
            queryset = AuditLog.objects.all()
            
            # 应用过滤
            if action:
                queryset = queryset.filter(action=action)
            
            if target_type:
                queryset = queryset.filter(target_type=target_type)
            
            if username:
                queryset = queryset.filter(username=username)
            
            if start_date:
                start_datetime = datetime.strptime(start_date, '%Y-%m-%d')
                queryset = queryset.filter(created_at__gte=start_datetime)
            
            if end_date:
                end_datetime = datetime.strptime(end_date, '%Y-%m-%d') + timedelta(days=1)
                queryset = queryset.filter(created_at__lt=end_datetime)
            
            # 限制导出数量
            queryset = queryset.order_by('-created_at')[:10000]
            
            # 创建CSV文件
            output = io.StringIO()
            writer = csv.writer(output)
            
            # 写入表头
            writer.writerow(['时间', '操作', '对象类型', '对象名称', '用户', '描述', '详情'])
            
            # 写入数据
            for log in queryset:
                writer.writerow([
                    log.created_at.strftime('%Y-%m-%d %H:%M:%S'),
                    dict(AuditLog.ACTION_TYPES).get(log.action, log.action),
                    dict(AuditLog.TARGET_TYPES).get(log.target_type, log.target_type),
                    log.target_name or '',
                    log.username or '',
                    log.description or '',
                    log.details or ''
                ])
            
            # 重置文件指针
            output.seek(0)
            
            # 创建HTTP响应
            response = HttpResponse(output.getvalue(), content_type='text/csv')
            response['Content-Disposition'] = f'attachment; filename="audit_logs_{datetime.now().strftime("%Y%m%d_%H%M%S")}.csv"'
            
            return response
            
        except Exception as e:
            logger.error(f"导出审计日志失败: {e}")
            return JsonResponse({
                'status': 'error',
                'message': str(e)
            })
    
    return JsonResponse({'status': 'error', 'message': 'Method not allowed'})