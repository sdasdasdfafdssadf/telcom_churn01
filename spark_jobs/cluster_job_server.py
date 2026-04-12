#!/usr/bin/env python3
"""
集群端作业服务 - 接收来自 Django 的作业请求并执行 Spark 作业

使用方式（在 node1 上运行）：
python cluster_job_server.py --host 0.0.0.0 --port 5000
"""
import argparse
import json
import os
import subprocess
import time
import uuid
from flask import Flask, request, jsonify
from threading import Thread, Lock

app = Flask(__name__)

_jobs = {}
_jobs_lock = Lock()
_spark_submit_path = "spark-submit"
_master_url = "spark://node1:7077"

def _find_spark_submit():
    """查找 spark-submit 命令的路径"""
    import shutil
    spark_submit = shutil.which("spark-submit")
    if spark_submit:
        return spark_submit
    
    spark_home = os.environ.get("SPARK_HOME")
    if spark_home:
        path = os.path.join(spark_home, "bin", "spark-submit")
        if os.path.exists(path):
            return path
        path = path + ".cmd"
        if os.path.exists(path):
            return path
    
    return "spark-submit"

def _run_spark_job(task_id, model_type):
    """执行 Spark 训练作业"""
    job_dir = os.path.dirname(os.path.abspath(__file__))
    job_path = os.path.join(job_dir, 'train_model_job.py')
    
    command = [
        _spark_submit_path,
        '--master', _master_url,
        '--executor-memory', '2g',
        '--executor-cores', '2',
        '--num-executors', '2',
        '--driver-memory', '2g',
        job_path,
        '--model_type', model_type,
        '--task_id', task_id
    ]
    
    with _jobs_lock:
        _jobs[task_id]['status'] = 'running'
        _jobs[task_id]['command'] = ' '.join(command)
    
    print(f"[{task_id}] Executing: {' '.join(command)}")
    
    try:
        process = subprocess.Popen(
            command,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            cwd=os.path.dirname(job_dir)
        )
        
        with _jobs_lock:
            _jobs[task_id]['process'] = process
        
        stdout, stderr = process.communicate(timeout=300)
        
        with _jobs_lock:
            _jobs[task_id]['stdout'] = stdout
            _jobs[task_id]['stderr'] = stderr
            
            if process.returncode == 0:
                result_file = f"/tmp/spark_job_result_{task_id}.json"
                if os.path.exists(result_file):
                    with open(result_file, 'r') as f:
                        result = json.load(f)
                    _jobs[task_id]['metrics'] = result.get('metrics')
                    _jobs[task_id]['model_path'] = result.get('model_path')
                    _jobs[task_id]['app_id'] = result.get('app_id')
                
                _jobs[task_id]['status'] = 'completed'
            else:
                _jobs[task_id]['status'] = 'failed'
                _jobs[task_id]['error'] = stderr[:500]
            
            _jobs[task_id]['end_time'] = time.time()
            _jobs[task_id]['process'] = None
        
    except subprocess.TimeoutExpired:
        with _jobs_lock:
            _jobs[task_id]['status'] = 'failed'
            _jobs[task_id]['error'] = 'Job timed out'
            _jobs[task_id]['end_time'] = time.time()
            if 'process' in _jobs[task_id] and _jobs[task_id]['process']:
                _jobs[task_id]['process'].kill()
    
    except Exception as e:
        with _jobs_lock:
            _jobs[task_id]['status'] = 'failed'
            _jobs[task_id]['error'] = str(e)
            _jobs[task_id]['end_time'] = time.time()

@app.route('/api/job/submit', methods=['POST'])
def submit_job():
    """接收作业提交请求"""
    try:
        data = request.get_json()
        model_type = data.get('model_type', 'random_forest')
        
        if model_type not in ['random_forest', 'logistic_regression']:
            return jsonify({'status': 'error', 'message': 'Unsupported model type'}), 400
        
        task_id = str(uuid.uuid4())
        
        with _jobs_lock:
            _jobs[task_id] = {
                'task_id': task_id,
                'model_type': model_type,
                'status': 'submitted',
                'start_time': time.time(),
                'process': None,
                'stdout': '',
                'stderr': '',
                'metrics': None,
                'error': None
            }
        
        Thread(target=_run_spark_job, args=(task_id, model_type), daemon=True).start()
        
        print(f"[{task_id}] Job submitted: {model_type}")
        
        return jsonify({
            'status': 'success',
            'task_id': task_id,
            'message': 'Job submitted successfully'
        })
    
    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e)}), 500

@app.route('/api/job/status/<task_id>', methods=['GET'])
def get_status(task_id):
    """获取作业状态"""
    with _jobs_lock:
        job = _jobs.get(task_id)
        if not job:
            return jsonify({'status': 'error', 'message': 'Job not found'}), 404
        
        response = {
            'task_id': task_id,
            'status': job.get('status'),
            'model_type': job.get('model_type'),
            'message': job.get('error', 'Running...')
        }
        
        if job.get('metrics'):
            response['metrics'] = job['metrics']
        if job.get('model_path'):
            response['model_path'] = job['model_path']
        if job.get('app_id'):
            response['app_id'] = job['app_id']
        
        return jsonify(response)

@app.route('/api/job/list', methods=['GET'])
def list_jobs():
    """列出所有作业"""
    with _jobs_lock:
        return jsonify(list(_jobs.values()))

@app.route('/api/job/cancel/<task_id>', methods=['POST'])
def cancel_job(task_id):
    """取消作业"""
    with _jobs_lock:
        job = _jobs.get(task_id)
        if not job:
            return jsonify({'status': 'error', 'message': 'Job not found'}), 404
        
        if job.get('process') and job['status'] == 'running':
            job['process'].kill()
            job['status'] = 'cancelled'
            job['end_time'] = time.time()
            return jsonify({'status': 'success', 'message': 'Job cancelled'})
        
        return jsonify({'status': 'error', 'message': 'Cannot cancel job'})

@app.route('/health', methods=['GET'])
def health_check():
    """健康检查"""
    return jsonify({'status': 'healthy', 'spark_master': _master_url})

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='Cluster Job Server')
    parser.add_argument('--host', type=str, default='0.0.0.0', help='Host to bind')
    parser.add_argument('--port', type=int, default=5000, help='Port to bind')
    args = parser.parse_args()
    
    _spark_submit_path = _find_spark_submit()
    print(f"Spark submit path: {_spark_submit_path}")
    print(f"Spark master: {_master_url}")
    print(f"Starting job server on {args.host}:{args.port}")
    
    app.run(host=args.host, port=args.port, debug=False)
