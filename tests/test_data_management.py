import unittest
from django.test import TestCase
from django.urls import reverse
import json
import os

class DataManagementTests(TestCase):
    """数据管理模块测试"""
    
    def setUp(self):
        """设置测试环境"""
        self.client = self.client_class()
        # 创建测试数据文件
        self.test_file_path = 'data/test_data.csv'
        os.makedirs('data', exist_ok=True)
        with open(self.test_file_path, 'w') as f:
            f.write('customerID,gender,SeniorCitizen,Partner,Dependents,tenure,PhoneService,MultipleLines,InternetService,OnlineSecurity,OnlineBackup,DeviceProtection,TechSupport,StreamingTV,StreamingMovies,Contract,PaperlessBilling,PaymentMethod,MonthlyCharges,TotalCharges,Churn\n')
            f.write('7590-VHVEG,Female,0,Yes,No,1,No,No phone service,DSL,No,Yes,No,No,No,No,Month-to-month,Yes,Electronic check,29.85,29.85,No\n')
            f.write('5575-GNVDE,Male,0,No,No,34,Yes,No,DSL,Yes,No,Yes,No,No,No,One year,No,Mailed check,56.95,1889.5,No\n')
    
    def tearDown(self):
        """清理测试环境"""
        if os.path.exists(self.test_file_path):
            os.remove(self.test_file_path)
    
    def test_list_data(self):
        """测试获取数据列表"""
        response = self.client.get(reverse('list_data'))
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.content)
        self.assertEqual(data['status'], 'success')
    
    def test_get_data_stats(self):
        """测试获取数据统计"""
        response = self.client.get(reverse('get_data_stats'))
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.content)
        self.assertEqual(data['status'], 'success')
        self.assertIn('stats', data)
    
    def test_get_dashboard_data(self):
        """测试获取Dashboard数据"""
        response = self.client.get(reverse('get_dashboard_data'))
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.content)
        self.assertEqual(data['status'], 'success')
        self.assertIn('data', data)
    
    def test_clear_dashboard_cache(self):
        """测试清除Dashboard缓存"""
        response = self.client.post(reverse('clear_dashboard_cache'))
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.content)
        self.assertEqual(data['status'], 'success')

if __name__ == '__main__':
    unittest.main()
