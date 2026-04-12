#!/usr/bin/env python3
"""
本地测试用作业服务 - 模拟集群作业服务（使用pandas+sklearn本地训练）

使用方式：
python local_job_server.py --host 0.0.0.0 --port 5000
"""
import argparse
import json
import os
import time
import uuid
from flask import Flask, request, jsonify
from threading import Thread, Lock

app = Flask(__name__)

_jobs = {}
_jobs_lock = Lock()

def _run_local_training(task_id, model_type):
    """本地训练（使用pandas+sklearn）"""
    with _jobs_lock:
        _jobs[task_id]['status'] = 'running'
    
    print(f"[{task_id}] Starting local training: {model_type}")
    
    try:
        import pandas as pd
        from sklearn.model_selection import train_test_split
        from sklearn.preprocessing import LabelEncoder
        from sklearn.ensemble import RandomForestClassifier
        from sklearn.linear_model import LogisticRegression
        from sklearn.metrics import (
            roc_auc_score, accuracy_score, 
            precision_score, recall_score, f1_score
        )
        
        data_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'data', 'Telco-Customer-Churn.csv')
        df = pd.read_csv(data_path)
        
        df['TotalCharges'] = pd.to_numeric(df['TotalCharges'], errors='coerce')
        df['TotalCharges'] = df['TotalCharges'].fillna(df['MonthlyCharges'])
        
        label_encoder = LabelEncoder()
        for col in ['gender', 'Partner', 'Dependents', 'PhoneService', 'MultipleLines',
                    'OnlineSecurity', 'OnlineBackup', 'DeviceProtection', 'TechSupport',
                    'StreamingTV', 'StreamingMovies', 'PaperlessBilling', 'Churn']:
            df[col] = label_encoder.fit_transform(df[col])
        
        df['InternetService'] = df['InternetService'].map({'DSL': 1, 'Fiber optic': 2, 'No': 0})
        df['Contract'] = df['Contract'].map({'Month-to-month': 1, 'One year': 2, 'Two year': 3})
        df['PaymentMethod'] = df['PaymentMethod'].map({
            'Electronic check': 1, 'Mailed check': 2,
            'Bank transfer (automatic)': 3, 'Credit card (automatic)': 4
        })
        
        feature_cols = [
            'gender', 'SeniorCitizen', 'Partner', 'Dependents', 'tenure',
            'PhoneService', 'MultipleLines', 'InternetService', 'OnlineSecurity',
            'OnlineBackup', 'DeviceProtection', 'TechSupport', 'StreamingTV',
            'StreamingMovies', 'Contract', 'PaperlessBilling', 'PaymentMethod',
            'MonthlyCharges', 'TotalCharges'
        ]
        
        X = df[feature_cols]
        y = df['Churn']
        
        X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)
        
        if model_type == 'random_forest':
            model = RandomForestClassifier(n_estimators=100, max_depth=10, random_state=42)
        else:
            model = LogisticRegression(max_iter=100, random_state=42)
        
        model.fit(X_train, y_train)
        y_pred = model.predict(X_test)
        y_prob = model.predict_proba(X_test)[:, 1]
        
        metrics = {
            'auc': round(roc_auc_score(y_test, y_prob), 4),
            'accuracy': round(accuracy_score(y_test, y_pred), 4),
            'precision': round(precision_score(y_test, y_pred), 4),
            'recall': round(recall_score(y_test, y_pred), 4),
            'f1': round(f1_score(y_test, y_pred), 4)
        }
        
        with _jobs_lock:
            _jobs[task_id]['status'] = 'completed'
            _jobs[task_id]['metrics'] = metrics
            _jobs[task_id]['model_path'] = f"models/local_{model_type}_model_{task_id[:8]}.pkl"
            _jobs[task_id]['end_time'] = time.time()
        
        print(f"[{task_id}] Training completed: {metrics}")
        
    except Exception as e:
        error_msg = str(e)
        print(f"[{task_id}] Error: {error_msg}")
        
        with _jobs_lock:
            _jobs[task_id]['status'] = 'failed'
            _jobs[task_id]['error'] = error_msg
            _jobs[task_id]['end_time'] = time.time()

@app.route('/api/job/submit', methods=['POST'])
def submit_job():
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
                'metrics': None,
                'error': None
            }
        
        Thread(target=_run_local_training, args=(task_id, model_type), daemon=True).start()
        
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
        
        return jsonify(response)

@app.route('/api/job/list', methods=['GET'])
def list_jobs():
    with _jobs_lock:
        return jsonify(list(_jobs.values()))

@app.route('/api/job/cancel/<task_id>', methods=['POST'])
def cancel_job(task_id):
    with _jobs_lock:
        job = _jobs.get(task_id)
        if not job:
            return jsonify({'status': 'error', 'message': 'Job not found'}), 404
        
        job['status'] = 'cancelled'
        job['end_time'] = time.time()
        return jsonify({'status': 'success', 'message': 'Job cancelled'})

@app.route('/health', methods=['GET'])
def health_check():
    return jsonify({'status': 'healthy', 'mode': 'local'})

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='Local Test Job Server')
    parser.add_argument('--host', type=str, default='0.0.0.0', help='Host to bind')
    parser.add_argument('--port', type=int, default=5000, help='Port to bind')
    args = parser.parse_args()
    
    print(f"Starting local job server on {args.host}:{args.port} (local mode)")
    app.run(host=args.host, port=args.port, debug=False)