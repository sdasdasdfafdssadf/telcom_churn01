from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
import json
from .models import Notification
from django.contrib.auth.models import User
from django.utils import timezone

@csrf_exempt
def get_notifications(request):
    """获取通知列表API"""
    if request.method == 'GET':
        try:
            # 获取用户ID（如果有）
            user_id = request.GET.get('user_id')
            
            if user_id:
                # 获取指定用户的通知
                notifications = Notification.objects.filter(user_id=user_id).order_by('-created_at')
            else:
                # 获取所有通知（管理员）
                notifications = Notification.objects.all().order_by('-created_at')
            
            # 序列化通知
            notification_list = []
            for notification in notifications:
                notification_list.append({
                    'id': notification.id,
                    'title': notification.title,
                    'message': notification.message,
                    'type': notification.notification_type,
                    'source': notification.source,
                    'is_read': notification.is_read,
                    'created_at': notification.created_at.isoformat(),
                    'read_at': notification.read_at.isoformat() if notification.read_at else None,
                    'user_id': notification.user.id if notification.user else None,
                    'user_username': notification.user.username if notification.user else None
                })
            
            return JsonResponse({
                'status': 'success',
                'notifications': notification_list
            })
        except Exception as e:
            return JsonResponse({'status': 'error', 'message': str(e)})
    return JsonResponse({'status': 'error', 'message': 'Method not allowed'})

@csrf_exempt
def get_unread_notifications(request):
    """获取未读通知API"""
    if request.method == 'GET':
        try:
            # 获取用户ID
            user_id = request.GET.get('user_id')
            
            if not user_id:
                return JsonResponse({'status': 'error', 'message': 'User ID is required'})
            
            # 获取未读通知
            notifications = Notification.objects.filter(user_id=user_id, is_read=False).order_by('-created_at')
            
            # 序列化通知
            notification_list = []
            for notification in notifications:
                notification_list.append({
                    'id': notification.id,
                    'title': notification.title,
                    'message': notification.message,
                    'type': notification.notification_type,
                    'source': notification.source,
                    'created_at': notification.created_at.isoformat()
                })
            
            return JsonResponse({
                'status': 'success',
                'notifications': notification_list,
                'unread_count': len(notification_list)
            })
        except Exception as e:
            return JsonResponse({'status': 'error', 'message': str(e)})
    return JsonResponse({'status': 'error', 'message': 'Method not allowed'})

@csrf_exempt
def mark_as_read(request):
    """标记通知为已读API"""
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            notification_id = data.get('notification_id')
            
            if not notification_id:
                return JsonResponse({'status': 'error', 'message': 'Notification ID is required'})
            
            # 获取通知并标记为已读
            notification = Notification.objects.get(id=notification_id)
            notification.mark_as_read()
            
            return JsonResponse({
                'status': 'success',
                'message': '通知已标记为已读'
            })
        except Notification.DoesNotExist:
            return JsonResponse({'status': 'error', 'message': '通知不存在'})
        except Exception as e:
            return JsonResponse({'status': 'error', 'message': str(e)})
    return JsonResponse({'status': 'error', 'message': 'Method not allowed'})

@csrf_exempt
def mark_all_as_read(request):
    """标记所有通知为已读API"""
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            user_id = data.get('user_id')
            
            if not user_id:
                return JsonResponse({'status': 'error', 'message': 'User ID is required'})
            
            # 标记所有未读通知为已读
            notifications = Notification.objects.filter(user_id=user_id, is_read=False)
            for notification in notifications:
                notification.mark_as_read()
            
            return JsonResponse({
                'status': 'success',
                'message': '所有通知已标记为已读',
                'count': notifications.count()
            })
        except Exception as e:
            return JsonResponse({'status': 'error', 'message': str(e)})
    return JsonResponse({'status': 'error', 'message': 'Method not allowed'})

@csrf_exempt
def create_notification(request):
    """创建通知API"""
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            title = data.get('title')
            message = data.get('message')
            notification_type = data.get('type', 'info')
            source = data.get('source', 'system')
            user_id = data.get('user_id')
            
            if not title or not message:
                return JsonResponse({'status': 'error', 'message': 'Title and message are required'})
            
            # 获取用户（如果有）
            user = None
            if user_id:
                user = User.objects.get(id=user_id)
            
            # 创建通知
            notification = Notification.create_notification(
                title=title,
                message=message,
                notification_type=notification_type,
                source=source,
                user=user
            )
            
            return JsonResponse({
                'status': 'success',
                'message': '通知创建成功',
                'notification_id': notification.id
            })
        except User.DoesNotExist:
            return JsonResponse({'status': 'error', 'message': '用户不存在'})
        except Exception as e:
            return JsonResponse({'status': 'error', 'message': str(e)})
    return JsonResponse({'status': 'error', 'message': 'Method not allowed'})

@csrf_exempt
def delete_notification(request):
    """删除通知API"""
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            notification_id = data.get('notification_id')
            
            if not notification_id:
                return JsonResponse({'status': 'error', 'message': 'Notification ID is required'})
            
            # 删除通知
            notification = Notification.objects.get(id=notification_id)
            notification.delete()
            
            return JsonResponse({
                'status': 'success',
                'message': '通知已删除'
            })
        except Notification.DoesNotExist:
            return JsonResponse({'status': 'error', 'message': '通知不存在'})
        except Exception as e:
            return JsonResponse({'status': 'error', 'message': str(e)})
    return JsonResponse({'status': 'error', 'message': 'Method not allowed'})
