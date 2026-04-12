#!/usr/bin/env python3
import requests
import time

def test_simple():
    print("=== 简单测试 ===")
    
    # 测试启动训练任务
    print("\n1. 启动训练任务...")
    train_data = {
        "model_type": "random_forest"
    }
    
    try:
        response = requests.post('http://localhost:8000/api/prediction/train/', json=train_data, timeout=30)
        print(f"状态码: {response.status_code}")
        
        if response.status_code == 200:
            result = response.json()
            task_id = result['task_id']
            print(f"Task ID: {task_id}")
            
            # 只检查几次状态
            print("\n2. 检查任务状态...")
            for i in range(5):
                response = requests.get(f'http://localhost:8000/api/prediction/training_status/?task_id={task_id}', timeout=10)
                status = response.json()
                print(f"   状态 {i+1}: {status.get('status')} - {status.get('message')[:50]}...")
                
                if status.get('status') in ['COMPLETED', 'FAILED']:
                    break
                
                time.sleep(5)
        else:
            print(f"请求失败: {response.text}")
            
    except Exception as e:
        print(f"请求异常: {e}")

if __name__ == "__main__":
    test_simple()