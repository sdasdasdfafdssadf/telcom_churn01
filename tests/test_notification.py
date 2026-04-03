import unittest
from django.test import TestCase
from django.urls import reverse
import json
from notification.models import Notification
from django.contrib.auth.models import User

class NotificationTests(TestCase):
    """通知模块测试"""
    
    def setUp(self):
        """设置测试环境"""
        self.client = self.client_class()
        # 创建测试用户
        self.user = User.objects.create_user(username='testuser', password='testpass')
        # 创建测试通知
        self.notification = Notification.objects.create(
            title='Test Notification',
            message='This is a test notification',
            notification_type='info',
            source='system',
            user=self.user
        )
    
    def test_get_notifications(self):
        """测试获取通知列表"""
        response = self.client.get(reverse('get_notifications') + f'?user_id={self.user.id}')
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.content)
        self.assertEqual(data['status'], 'success')
    
    def test_get_unread_notifications(self):
        """测试获取未读通知"""
        response = self.client.get(reverse('get_unread_notifications') + f'?user_id={self.user.id}')
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.content)
        self.assertEqual(data['status'], 'success')
    
    def test_mark_as_read(self):
        """测试标记通知为已读"""
        response = self.client.post(reverse('mark_as_read'), json.dumps({
            'notification_id': self.notification.id
        }), content_type='application/json')
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.content)
        self.assertEqual(data['status'], 'success')
    
    def test_mark_all_as_read(self):
        """测试标记所有通知为已读"""
        response = self.client.post(reverse('mark_all_as_read'), json.dumps({
            'user_id': self.user.id
        }), content_type='application/json')
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.content)
        self.assertEqual(data['status'], 'success')
    
    def test_create_notification(self):
        """测试创建通知"""
        response = self.client.post(reverse('create_notification'), json.dumps({
            'title': 'New Test Notification',
            'message': 'This is a new test notification',
            'type': 'success',
            'source': 'user',
            'user_id': self.user.id
        }), content_type='application/json')
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.content)
        self.assertEqual(data['status'], 'success')
    
    def test_delete_notification(self):
        """测试删除通知"""
        response = self.client.post(reverse('delete_notification'), json.dumps({
            'notification_id': self.notification.id
        }), content_type='application/json')
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.content)
        self.assertEqual(data['status'], 'success')

if __name__ == '__main__':
    unittest.main()
