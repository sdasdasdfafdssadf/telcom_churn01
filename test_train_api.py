#!/usr/bin/env python3
import requests
import time
import json

def test_train_api():
    print("=== 测试模型训练API ===")
    
    # 1. 启动训练任务
    print("\n1. 启动模型训练任务...")
    train_data = {
        "model_type": "random_forest"
    }
    
    try:
        response = requests.post('http://localhost:8000/api/prediction/train/', json=train_data)
        print(f"状态码: {response.status_code}")
        
        if response.status_code == 200:
            result = response.json()
            print(f"响应: {json.dumps(result, indent=2)}")
            
            if 'task_id' in result:
                task_id = result['task_id']
                print(f"\n2. 获取训练任务状态 (task_id: {task_id})")
                
                # 轮询等待训练完成
                for i in range(30):
                    status_response = requests.get(f'http://localhost:8000/api/prediction/training_status/?task_id={task_id}')
                    status_result = status_response.json()
                    print(f"   状态 {i+1}: {status_result.get('status', 'unknown')} - {status_result.get('message', '')}")
                    
                    if status_result.get('status') == 'COMPLETED':
                        print("\n3. 训练完成！")
                        print(f"   模型类型: {status_result.get('model_type')}")
                        print(f"   评估指标: {json.dumps(status_result.get('metrics', {}), indent=2)}")
                        print(f"   模型路径: {status_result.get('model_path')}")
                        break
                    elif status_result.get('status') == 'FAILED':
                        print(f"\n3. 训练失败: {status_result.get('message')}")
                        break
                    
                    time.sleep(2)
            else:
                print("错误: 响应中没有task_id")
        else:
            print(f"请求失败: {response.text}")
            
    except Exception as e:
        print(f"请求异常: {e}")

if __name__ == "__main__":
    test_train_api()