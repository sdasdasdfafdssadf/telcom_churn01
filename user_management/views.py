from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.models import User
from django.contrib.auth.decorators import login_required, user_passes_test
from django.shortcuts import get_object_or_404
import json
from .models import UserProfile

# 检查是否为管理员
def is_admin(user):
    return user.is_authenticated and user.userprofile.role == 'admin'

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
                return JsonResponse({
                    'status': 'success',
                    'message': '登录成功',
                    'user_id': user.id,
                    'username': user.username,
                    'role': user.userprofile.role
                })
            else:
                return JsonResponse({'status': 'error', 'message': '用户名或密码错误'})
        except Exception as e:
            return JsonResponse({'status': 'error', 'message': str(e)})
    return JsonResponse({'status': 'error', 'message': 'Method not allowed'})

@login_required
def user_logout(request):
    """用户登出API"""
    if request.method == 'POST':
        try:
            logout(request)
            return JsonResponse({'status': 'success', 'message': '登出成功'})
        except Exception as e:
            return JsonResponse({'status': 'error', 'message': str(e)})
    return JsonResponse({'status': 'error', 'message': 'Method not allowed'})

@login_required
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

@login_required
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

@login_required
@user_passes_test(is_admin)
def list_users(request):
    """列出所有用户API（管理员权限）"""
    if request.method == 'GET':
        try:
            users = User.objects.all()
            user_list = []
            for user in users:
                user_profile = user.userprofile
                user_list.append({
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
                })
            return JsonResponse({
                'status': 'success',
                'users': user_list
            })
        except Exception as e:
            return JsonResponse({'status': 'error', 'message': str(e)})
    return JsonResponse({'status': 'error', 'message': 'Method not allowed'})

@login_required
@user_passes_test(is_admin)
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

@login_required
@user_passes_test(is_admin)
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

@login_required
@user_passes_test(is_admin)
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
