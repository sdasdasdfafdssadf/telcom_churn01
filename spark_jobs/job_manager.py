#!/usr/bin/env python3
"""
Spark作业管理器 - 负责提交作业和跟踪状态
"""
import json
import os
import subprocess
import time
import uuid
from threading import Thread, Lock
from typing import Dict, Optional

class SparkJobManager:
    def __init__(self):
        self._jobs: Dict[str, dict] = {}
        self._lock = Lock()
        self._spark_submit_path = self._find_spark_submit()
        self._master_url = "spark://node1:7077"
    
    def _find_spark_submit(self) -> str:
        """查找 spark-submit 命令的路径"""
        import shutil
        spark_submit = shutil.which("spark-submit")
        if spark_submit:
            return spark_submit
        
        import os
        spark_home = os.environ.get("SPARK_HOME")
        if spark_home:
            path = os.path.join(spark_home, "bin", "spark-submit")
            if os.path.exists(path):
                return path
            path = path + ".cmd"
            if os.path.exists(path):
                return path
        
        return "spark-submit"
    
    def submit_training_job(self, model_type: str = "random_forest") -> str:
        """提交训练作业"""
        task_id = str(uuid.uuid4())
        
        with self._lock:
            self._jobs[task_id] = {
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
        
        Thread(target=self._run_job, args=(task_id, model_type), daemon=True).start()
        return task_id
    
    def _run_job(self, task_id: str, model_type: str):
        """在后台运行Spark作业"""
        job_path = os.path.join(os.path.dirname(__file__), 'train_model_job.py')
        
        command = [
            self._spark_submit_path,
            '--master', self._master_url,
            '--executor-memory', '2g',
            '--executor-cores', '2',
            '--num-executors', '2',
            '--driver-memory', '2g',
            job_path,
            '--model_type', model_type,
            '--task_id', task_id
        ]
        
        with self._lock:
            self._jobs[task_id]['status'] = 'running'
            self._jobs[task_id]['command'] = ' '.join(command)
        
        print(f"[{task_id}] Executing: {' '.join(command)}")
        
        try:
            process = subprocess.Popen(
                command,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                cwd=os.path.dirname(os.path.dirname(__file__))
            )
            
            with self._lock:
                self._jobs[task_id]['process'] = process
            
            stdout, stderr = process.communicate(timeout=300)
            
            with self._lock:
                self._jobs[task_id]['stdout'] = stdout
                self._jobs[task_id]['stderr'] = stderr
                
                if process.returncode == 0:
                    result_file = f"/tmp/spark_job_result_{task_id}.json"
                    if os.path.exists(result_file):
                        with open(result_file, 'r') as f:
                            result = json.load(f)
                        self._jobs[task_id]['metrics'] = result.get('metrics')
                        self._jobs[task_id]['model_path'] = result.get('model_path')
                        self._jobs[task_id]['app_id'] = result.get('app_id')
                    
                    self._jobs[task_id]['status'] = 'completed'
                else:
                    self._jobs[task_id]['status'] = 'failed'
                    self._jobs[task_id]['error'] = stderr[:500]
                
                self._jobs[task_id]['end_time'] = time.time()
                self._jobs[task_id]['process'] = None
            
        except subprocess.TimeoutExpired:
            with self._lock:
                self._jobs[task_id]['status'] = 'failed'
                self._jobs[task_id]['error'] = 'Job timed out'
                self._jobs[task_id]['end_time'] = time.time()
                if 'process' in self._jobs[task_id] and self._jobs[task_id]['process']:
                    self._jobs[task_id]['process'].kill()
        
        except Exception as e:
            with self._lock:
                self._jobs[task_id]['status'] = 'failed'
                self._jobs[task_id]['error'] = str(e)
                self._jobs[task_id]['end_time'] = time.time()
    
    def get_job_status(self, task_id: str) -> Optional[dict]:
        """获取作业状态"""
        with self._lock:
            return self._jobs.get(task_id)
    
    def list_jobs(self) -> list:
        """列出所有作业"""
        with self._lock:
            return list(self._jobs.values())
    
    def cancel_job(self, task_id: str) -> bool:
        """取消作业"""
        with self._lock:
            job = self._jobs.get(task_id)
            if not job:
                return False
            
            if job.get('process') and job['status'] == 'running':
                job['process'].kill()
                job['status'] = 'cancelled'
                job['end_time'] = time.time()
                return True
            
            return False

_job_manager = SparkJobManager()

def get_job_manager() -> SparkJobManager:
    return _job_manager