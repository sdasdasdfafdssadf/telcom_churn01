import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'telcom_churn.settings')
django.setup()

from django.contrib.auth.models import User
from user_management.models import UserProfile

# 检查admin用户是否已存在
if not User.objects.filter(username='admin').exists():
    user = User.objects.create_user(
        username='admin',
        email='admin@example.com',
        password='admin'
    )
    # 更新用户档案，设置角色为admin
    user.userprofile.role = 'admin'
    user.userprofile.save()
    print(f"用户 admin 已创建，密码为 admin")
else:
    # 如果用户已存在，更新密码和角色
    user = User.objects.get(username='admin')
    user.set_password('admin')
    user.save()
    user.userprofile.role = 'admin'
    user.userprofile.save()
    print(f"用户 admin 已存在，密码已更新为 admin")