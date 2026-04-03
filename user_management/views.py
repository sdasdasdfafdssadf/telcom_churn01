from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.models import User

from django.shortcuts import get_object_or_404
from functools import wraps
import json
from .models import UserProfile

# 自定义登录装饰器，返回JSON响应而不是重定向
def json_login_required(view_func):
    @wraps(view_func)
    def _wrapped_view(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return JsonResponse({'status': 'error', 'message': '请先登录'}, status=401)
        return view_func(request, *args, **kwargs)
    return _wrapped_view

# 检查是否为管理员
def is_admin(user):
    if not user.is_authenticated:
        return False
    # 如果是超级用户，直接返回True
    if user.is_superuser:
        return True
    try:
        return user.userprofile.role == 'admin'
    except UserProfile.DoesNotExist:
        # 如果用户没有UserProfile记录，默认不是管理员
        return False

# 自定义管理员权限装饰器，返回JSON响应而不是重定向
def json_admin_required(view_func):
    @wraps(view_func)
    def _wrapped_view(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return JsonResponse({'status': 'error', 'message': '请先登录'}, status=401)
        if not is_admin(request.user):
            return JsonResponse({'status': 'error', 'message': '无管理员权限'}, status=403)
        return view_func(request, *args, **kwargs)
    return _wrapped_view

@csrf_exempt
def register(request):
    """用户注册API"""
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            username = data.get('username')
            email = data.get('email')
            password = data.get('password')
            role = data.get('role', 'user')
            department = data.get('department')
            phone = data.get('phone')
            
            # 检查用户名是否已存在
            if User.objects.filter(username=username).exists():
                return JsonResponse({'status': 'error', 'message': '用户名已存在'})
            
            # 创建用户
            user = User.objects.create_user(
                username=username,
                email=email,
                password=password
            )
            
            # 更新用户档案
            user_profile = user.userprofile
            user_profile.role = role
            user_profile.department = department
            user_profile.phone = phone
            user_profile.save()
            
            return JsonResponse({
                'status': 'success',
                'message': '注册成功',
                'user_id': user.id,
                'username': user.username,
                'role': user_profile.role
            })
        except Exception as e:
            return JsonResponse({'status': 'error', 'message': str(e)})
    return JsonResponse({'status': 'error', 'message': 'Method not allowed'})

@csrf_exempt
def user_login(request):
    """用户登录API"""
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            username = data.get('username')
            password = data.get('password')
            
            # 验证用户
            user = authenticate(username=username, password=password)
            if user is not None:
                login(request, user)
                try:
                    role = user.userprofile.role
                except UserProfile.DoesNotExist:
                    # 如果用户没有UserProfile记录，使用默认角色
                    role = 'user'
                return JsonResponse({
                    'status': 'success',
                    'message': '登录成功',
                    'user_id': user.id,
                    'username': user.username,
                    'role': role
                })
            else:
                return JsonResponse({'status': 'error', 'message': '用户名或密码错误'})
        except Exception as e:
            return JsonResponse({'status': 'error', 'message': str(e)})
    return JsonResponse({'status': 'error', 'message': 'Method not allowed'})

@json_login_required
def user_logout(request):
    """用户登出API"""
    if request.method == 'POST':
        try:
            logout(request)
            return JsonResponse({'status': 'success', 'message': '登出成功'})
        except Exception as e:
            return JsonResponse({'status': 'error', 'message': str(e)})
    return JsonResponse({'status': 'error', 'message': 'Method not allowed'})

@json_login_required
def get_profile(request):
    """获取用户个人资料API"""
    if request.method == 'GET':
        try:
            user = request.user
            user_profile = user.userprofile
            return JsonResponse({
                'status': 'success',
                'user': {
                    'id': user.id,
                    'username': user.username,
                    'email': user.email,
                    'first_name': user.first_name,
                    'last_name': user.last_name,
                    'role': user_profile.role,
                    'department': user_profile.department,
                    'phone': user_profile.phone,
                    'created_at': user_profile.created_at.strftime('%Y-%m-%d %H:%M:%S')
                }
            })
        except Exception as e:
            return JsonResponse({'status': 'error', 'message': str(e)})
    return JsonResponse({'status': 'error', 'message': 'Method not allowed'})

@json_login_required
def update_profile(request):
    """更新用户个人资料API"""
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            user = request.user
            
            # 更新用户基本信息
            if 'email' in data:
                user.email = data['email']
            if 'first_name' in data:
                user.first_name = data['first_name']
            if 'last_name' in data:
                user.last_name = data['last_name']
            if 'password' in data and data['password']:
                user.set_password(data['password'])
            user.save()
            
            # 更新用户档案
            user_profile = user.userprofile
            if 'department' in data:
                user_profile.department = data['department']
            if 'phone' in data:
                user_profile.phone = data['phone']
            user_profile.save()
            
            return JsonResponse({
                'status': 'success',
                'message': '个人资料更新成功'
            })
        except Exception as e:
            return JsonResponse({'status': 'error', 'message': str(e)})
    return JsonResponse({'status': 'error', 'message': 'Method not allowed'})

@json_login_required
@json_admin_required
def list_users(request):
    """列出所有用户API（管理员权限）"""
    if request.method == 'GET':
        try:
            users = User.objects.all()
            user_list = []
            for user in users:
                try:
                    user_profile = user.userprofile
                    role = user_profile.role
                    department = user_profile.department
                    phone = user_profile.phone
                    created_at = user_profile.created_at.strftime('%Y-%m-%d %H:%M:%S')
                except UserProfile.DoesNotExist:
                    # 如果用户没有UserProfile记录，使用默认值
                    role = 'user'
                    department = ''
                    phone = ''
                    created_at = user.date_joined.strftime('%Y-%m-%d %H:%M:%S')
                user_list.append({
                    'id': user.id,
                    'username': user.username,
                    'email': user.email,
                    'first_name': user.first_name,
                    'last_name': user.last_name,
                    'role': role,
                    'department': department,
                    'phone': phone,
                    'created_at': created_at,
                    'is_active': user.is_active
                })
            return JsonResponse({
                'status': 'success',
                'users': user_list
            })
        except Exception as e:
            return JsonResponse({'status': 'error', 'message': str(e)})
    return JsonResponse({'status': 'error', 'message': 'Method not allowed'})

@json_login_required
@json_admin_required
def get_user(request, user_id):
    """获取单个用户信息API（管理员权限）"""
    if request.method == 'GET':
        try:
            user = get_object_or_404(User, id=user_id)
            user_profile = user.userprofile
            return JsonResponse({
                'status': 'success',
                'user': {
                    'id': user.id,
                    'username': user.username,
                    'email': user.email,
                    'first_name': user.first_name,
                    'last_name': user.last_name,
                    'role': user_profile.role,
                    'department': user_profile.department,
                    'phone': user_profile.phone,
                    'created_at': user_profile.created_at.strftime('%Y-%m-%d %H:%M:%S'),
                    'is_active': user.is_active
                }
            })
        except Exception as e:
            return JsonResponse({'status': 'error', 'message': str(e)})
    return JsonResponse({'status': 'error', 'message': 'Method not allowed'})

@json_login_required
@json_admin_required
def update_user(request, user_id):
    """更新用户信息API（管理员权限）"""
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            user = get_object_or_404(User, id=user_id)
            
            # 更新用户基本信息
            if 'email' in data:
                user.email = data['email']
            if 'first_name' in data:
                user.first_name = data['first_name']
            if 'last_name' in data:
                user.last_name = data['last_name']
            if 'password' in data and data['password']:
                user.set_password(data['password'])
            if 'is_active' in data:
                user.is_active = data['is_active']
            user.save()
            
            # 更新用户档案
            user_profile = user.userprofile
            if 'role' in data:
                user_profile.role = data['role']
            if 'department' in data:
                user_profile.department = data['department']
            if 'phone' in data:
                user_profile.phone = data['phone']
            user_profile.save()
            
            return JsonResponse({
                'status': 'success',
                'message': '用户信息更新成功'
            })
        except Exception as e:
            return JsonResponse({'status': 'error', 'message': str(e)})
    return JsonResponse({'status': 'error', 'message': 'Method not allowed'})

@json_login_required
@json_admin_required
def delete_user(request, user_id):
    """删除用户API（管理员权限）"""
    if request.method == 'POST':
        try:
            user = get_object_or_404(User, id=user_id)
            # 不允许删除当前登录用户
            if user == request.user:
                return JsonResponse({'status': 'error', 'message': '不能删除当前登录用户'})
            user.delete()
            return JsonResponse({
                'status': 'success',
                'message': '用户删除成功'
            })
        except Exception as e:
            return JsonResponse({'status': 'error', 'message': str(e)})
    return JsonResponse({'status': 'error', 'message': 'Method not allowed'})
