import unittest
from django.test import TestCase
from django.urls import reverse
import json
from model_management.models import ModelVersion, ModelDeployment, ModelPerformance
from django.contrib.auth.models import User

class ModelManagementTests(TestCase):
    """模型管理模块测试"""
    
    def setUp(self):
        """设置测试环境"""
        self.client = self.client_class()
        # 创建测试用户
        self.user = User.objects.create_user(username='testuser', password='testpass')
        # 创建测试模型版本
        self.model_version = ModelVersion.objects.create(
            model_name='Test Model',
            version='1.0.0',
            description='Test model for testing',
            status='active',
            accuracy=0.85,
            precision=0.80,
            recall=0.75,
            f1_score=0.77,
            created_by=self.user
        )
    
    def test_list_models(self):
        """测试获取模型列表"""
        response = self.client.get(reverse('list_models'))
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.content)
        self.assertEqual(data['status'], 'success')
    
    def test_get_model_detail(self):
        """测试获取模型详情"""
        response = self.client.get(reverse('get_model_detail', args=[self.model_version.id]))
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.content)
        self.assertEqual(data['status'], 'success')
    
    def test_get_model_statistics(self):
        """测试获取模型统计"""
        response = self.client.get(reverse('get_model_statistics'))
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.content)
        self.assertEqual(data['status'], 'success')
    
    def test_get_filter_options(self):
        """测试获取过滤选项"""
        response = self.client.get(reverse('get_filter_options'))
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.content)
        self.assertEqual(data['status'], 'success')

if __name__ == '__main__':
    unittest.main()
