#!/usr/bin/env python3
"""
Django端集群作业客户端 - 通过HTTP调用集群上的作业服务
"""
import json
import requests
import time
from typing import Optional, Dict

class ClusterJobClient:
    def __init__(self, base_url: str = "http://localhost:5000"):
        self.base_url = base_url
    
    def submit_job(self, model_type: str = "random_forest") -> Optional[str]:
        """提交训练作业到集群"""
        try:
            response = requests.post(
                f"{self.base_url}/api/job/submit",
                json={"model_type": model_type},
                timeout=30
            )
            
            if response.status_code == 200:
                result = response.json()
                return result.get('task_id')
            
            print(f"Failed to submit job: {response.text}")
            return None
        
        except Exception as e:
            print(f"Error submitting job: {e}")
            return None
    
    def get_job_status(self, task_id: str) -> Optional[Dict]:
        """获取作业状态"""
        try:
            response = requests.get(
                f"{self.base_url}/api/job/status/{task_id}",
                timeout=30
            )
            
            if response.status_code == 200:
                return response.json()
            
            print(f"Failed to get job status: {response.text}")
            return None
        
        except Exception as e:
            print(f"Error getting job status: {e}")
            return None
    
    def cancel_job(self, task_id: str) -> bool:
        """取消作业"""
        try:
            response = requests.post(
                f"{self.base_url}/api/job/cancel/{task_id}",
                timeout=30
            )
            
            return response.status_code == 200
        
        except Exception as e:
            print(f"Error canceling job: {e}")
            return False
    
    def list_jobs(self) -> Optional[list]:
        """列出所有作业"""
        try:
            response = requests.get(
                f"{self.base_url}/api/job/list",
                timeout=30
            )
            
            if response.status_code == 200:
                return response.json()
            
            return None
        
        except Exception as e:
            print(f"Error listing jobs: {e}")
            return None
    
    def health_check(self) -> bool:
        """检查集群服务是否健康"""
        try:
            response = requests.get(f"{self.base_url}/health", timeout=10)
            return response.status_code == 200
        except Exception:
            return False

_default_client = ClusterJobClient()

def get_cluster_client() -> ClusterJobClient:
    return _default_client