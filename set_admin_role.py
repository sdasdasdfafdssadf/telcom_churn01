import os
import django

# 设置Django环境
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'telcom_churn.settings')
django.setup()

from django.contrib.auth.models import User
from user_management.models import UserProfile

# 获取超级用户
admin_user = User.objects.get(username='admin')

# 更新用户角色为admin
admin_user.userprofile.role = 'admin'
admin_user.userprofile.save()

print(f"用户 {admin_user.username} 的角色已设置为 admin")
