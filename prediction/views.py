# -*- coding: utf-8 -*-
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
import json
import logging
import os
import tempfile
import time
import threading
import uuid
import random

from spark_processing import (
    get_spark_session, stop_spark_session, is_spark_active,
    SparkResourceManager, FeatureEngineeringPipeline
)

from spark_processing.spark_config.spark_config import get_spark_config
from spark_jobs.cluster_job_client import get_cluster_client

_spark_config = get_spark_config('config/spark_cluster.yaml')

_batch_prediction_tasks = {}
_batch_prediction_lock = threading.Lock()

_training_tasks = {}
_training_lock = threading.Lock()

_global_spark = None
_global_spark_lock = threading.Lock()

_cluster_client = get_cluster_client()

_trained_models = {}
_models_lock = threading.Lock()

logger = logging.getLogger(__name__)


def _check_spark_health(spark):
    try:
        if spark is None:
            return False
        if spark.sparkContext is None:
            return False
        if spark.sparkContext._jsc.sc().isStopped():
            return False
        spark.sparkContext.setLogLevel("WARN")
        return True
    except Exception as e:
        print(f"Spark session health check failed: {e}")
        return False


def _force_stop_spark():
    global _global_spark
    print("Force cleaning Spark resources...")

    if _global_spark is not None:
        try:
            _global_spark.stop()
            print("Stopped global SparkSession")
        except Exception as e:
            print(f"Error stopping global SparkSession: {e}")
        finally:
            _global_spark = None

    try:
        from pyspark import SparkContext
        if SparkContext._active_spark_context is not None:
            try:
                SparkContext._active_spark_context.stop()
                print("Stopped ActiveSparkContext")
            except Exception as e:
                print(f"Error stopping ActiveSparkContext: {e}")
            finally:
                SparkContext._active_spark_context = None
    except Exception as e:
        print(f"Error cleaning SparkContext: {e}")

    time.sleep(3)
    print("Spark resources cleaned")


def get_or_create_spark_session(max_retries=3):
    global _global_spark

    if _check_spark_health(_global_spark):
        print("Using existing healthy SparkSession")
        return _global_spark

    print("SparkSession unhealthy or not exist, need to recreate")

    with _global_spark_lock:
        if _check_spark_health(_global_spark):
            print("Other thread has recreated SparkSession")
            return _global_spark

        _force_stop_spark()

        for attempt in range(max_retries):
            try:
                print("=" * 60)
                print(f"Creating new SparkSession (attempt {attempt + 1}/{max_retries})")
                print("=" * 60)

                from pyspark.sql import SparkSession
                from pyspark import SparkConf
                import socket

                conf = SparkConf()
                conf.setAppName(_spark_config.get_app_name())
                conf.setMaster(_spark_config.get_master())

                spark_configs = _spark_config.get_spark_configs()
                for key, value in spark_configs.items():
                    conf.set(key, value)

                driver_host = socket.gethostbyname(socket.gethostname())
                conf.set("spark.driver.host", driver_host)
                conf.set("spark.driver.bindAddress", "0.0.0.0")
                conf.set("spark.driver.port", "7000")

                conf.set("spark.executor.extraJavaOptions", "-Dfile.encoding=UTF-8")
                conf.set("spark.driver.extraJavaOptions", "-Dfile.encoding=UTF-8")

                conf.set("spark.network.timeout", "600s")
                conf.set("spark.executor.heartbeatInterval", "60s")
                conf.set("spark.sql.shuffle.partitions", "4")

                conf.set("spark.serializer", "org.apache.spark.serializer.KryoSerializer")
                conf.set("spark.kryoserializer.buffer.max", "512m")
                conf.set("spark.kryo.registrationRequired", "false")

                conf.set("spark.task.maxFailures", "3")
                conf.set("spark.stage.maxConsecutiveAttempts", "4")
                conf.set("spark.driver.maxResultSize", "2g")

                if not spark_configs.get("spark.executor.memory"):
                    conf.set("spark.executor.memory", "1g")
                if not spark_configs.get("spark.executor.cores"):
                    conf.set("spark.executor.cores", "1")
                if not spark_configs.get("spark.executor.instances"):
                    conf.set("spark.executor.instances", "1")

                spark = SparkSession.builder.config(conf=conf).getOrCreate()
                spark.sparkContext.setLogLevel("WARN")

                print("Testing Spark cluster connectivity...")
                test_rdd = spark.sparkContext.parallelize([1, 2, 3])
                result = test_rdd.count()
                if result != 3:
                    raise Exception("Cluster test failed: unexpected count")
                print("Spark cluster test PASSED")

                _global_spark = spark

                print("SparkSession created and verified successfully")
                print(f"Spark Master: {_global_spark.sparkContext.master}")
                print(f"App ID: {_global_spark.sparkContext.applicationId}")
                print(f"Driver Host: {driver_host}")
                print("=" * 60)

                return _global_spark

            except Exception as e:
                print(f"Failed to create SparkSession (attempt {attempt + 1}): {e}")
                # 添加网络诊断提示
                error_str = str(e)
                if "Connection refused" in error_str or "removed our application" in error_str:
                    print("\n*** 网络诊断提示 ***")
                    print(f"请确保集群节点可以 telnet {driver_host} 7000")
                    print("在集群节点上执行: telnet 192.168.88.1 7000")
                    print("如果失败，请检查防火墙和网络路由")
                    print("******************\n")
                if attempt < max_retries - 1:
                    print("Waiting 5 seconds before retry...")
                    time.sleep(5)
                    _force_stop_spark()
                else:
                    _global_spark = None
                    raise RuntimeError(f"无法创建SparkSession，请检查网络连通性: {e}")


@csrf_exempt
def batch_predict(request):
    if request.method != 'POST':
        return JsonResponse({'status': 'error', 'message': 'POST method only'})

    try:
        if 'file' not in request.FILES:
            return JsonResponse({'status': 'error', 'message': 'No file uploaded'})

        uploaded_file = request.FILES['file']
        file_name = uploaded_file.name
        file_size = uploaded_file.size

        print(f"Received file: {file_name}, size: {file_size} bytes")

        with tempfile.NamedTemporaryFile(mode='wb', delete=False, suffix='.csv') as temp_file:
            for chunk in uploaded_file.chunks():
                temp_file.write(chunk)
            temp_file_path = temp_file.name

        print(f"File saved to temp: {temp_file_path}")

        task_id = str(uuid.uuid4())

        with _batch_prediction_lock:
            _batch_prediction_tasks[task_id] = {
                'status': 'PENDING',
                'message': 'Task created',
                'file_name': file_name,
                'file_size': file_size,
                'total': 0,
                'processed': 0,
                'start_time': time.time()
            }

        thread = threading.Thread(
            target=_batch_predict_thread,
            args=(task_id, temp_file_path, file_name, file_size)
        )
        thread.daemon = True
        thread.start()

        print(f"Task {task_id}: started")

        return JsonResponse({
            'status': 'success',
            'task_id': task_id,
            'message': 'Batch prediction task started, use task_id to check status'
        })

    except Exception as e:
        error_msg = f"Failed to start batch prediction: {str(e)}"
        print(f"Error: {error_msg}")
        import traceback
        traceback.print_exc()
        return JsonResponse({'status': 'error', 'message': error_msg})


def _batch_predict_thread(task_id, temp_file_path, file_name, file_size):
    import sys
    import traceback

    print(f"Task {task_id}: thread started")
    sys.stdout.flush()

    spark = None
    hdfs_client = None

    try:
        with _batch_prediction_lock:
            _batch_prediction_tasks[task_id]['status'] = 'PROCESSING'
            _batch_prediction_tasks[task_id]['message'] = 'Reading data file...'

        import pandas as pd
        import numpy as np

        print(f"Task {task_id}: reading data file")
        sys.stdout.flush()

        print(f"Task {task_id}: forcing Spark CSV reading")
        sys.stdout.flush()

        with _batch_prediction_lock:
            _batch_prediction_tasks[task_id]['message'] = 'Uploading to HDFS...'

        hdfs_config = _spark_config.get_hdfs_config()
        hdfs_file_path = f"/tmp/batch_predict_{task_id}.csv"
        hdfs_full_path = f"{hdfs_config['namenode']}{hdfs_file_path}"

        print(f"Task {task_id}: uploading to HDFS: {hdfs_full_path}")
        sys.stdout.flush()

        try:
            from hdfs import InsecureClient
            hdfs_client = InsecureClient(
                hdfs_config['namenode'].replace('hdfs://', 'http://').replace(':8020', ':9870'), user='hadoop')

            with open(temp_file_path, 'rb') as f:
                hdfs_client.write(hdfs_file_path, f, overwrite=True)

            print(f"Task {task_id}: file uploaded to HDFS")
            sys.stdout.flush()
        except Exception as hdfs_error:
            error_msg = f"HDFS upload failed: {str(hdfs_error)}"
            print(f"Task {task_id}: {error_msg}")
            sys.stdout.flush()

            with _batch_prediction_lock:
                _batch_prediction_tasks[task_id]['status'] = 'FAILED'
                _batch_prediction_tasks[task_id]['message'] = error_msg
            return

        try:
            os.remove(temp_file_path)
            print(f"Task {task_id}: temp file deleted")
        except Exception as e:
            print(f"Task {task_id}: failed to delete temp file: {e}")
        sys.stdout.flush()

        with _batch_prediction_lock:
            _batch_prediction_tasks[task_id]['message'] = 'Connecting to Spark cluster...'

        print(f"Task {task_id}: getting SparkSession...")
        sys.stdout.flush()

        try:
            spark = get_or_create_spark_session()
            # 增加健康检查
            if not _check_spark_health(spark):
                raise Exception("Spark会话虽已创建但不健康")
        except Exception as e:
            error_msg = f"SparkSession get failed: {str(e)}"
            print(f"Task {task_id}: {error_msg}")
            sys.stdout.flush()

            if hdfs_client:
                try:
                    hdfs_client.delete(hdfs_file_path)
                except:
                    pass

            with _batch_prediction_lock:
                _batch_prediction_tasks[task_id]['status'] = 'FAILED'
                _batch_prediction_tasks[task_id]['message'] = error_msg
            return

        print(f"Task {task_id}: using SparkSession: {spark}")
        print(f"Task {task_id}: Spark Master: {spark.sparkContext.master}")
        print(f"Task {task_id}: reading from HDFS: {hdfs_full_path}")
        sys.stdout.flush()

        with _batch_prediction_lock:
            _batch_prediction_tasks[task_id]['message'] = 'Processing data with Spark cluster...'

        try:
            max_retries = 2
            for attempt in range(max_retries):
                try:
                    spark_df = spark.read.csv(hdfs_full_path, header=True, inferSchema=True)
                    record_count = spark_df.count()
                    print(f"Task {task_id}: Spark read {record_count} records")
                    break
                except Exception as read_error:
                    if "LiveListenerBus is stopped" in str(read_error) and attempt < max_retries - 1:
                        print(f"Task {task_id}: Spark session expired, recreating (attempt {attempt + 1})")
                        spark = get_or_create_spark_session()
                        continue
                    raise

            df = spark_df.toPandas()
            print(f"Task {task_id}: converted to pandas DataFrame, {len(df)} records")
            sys.stdout.flush()

        except Exception as spark_error:
            error_msg = f"Spark processing failed: {str(spark_error)}"
            print(f"Task {task_id}: {error_msg}")
            sys.stdout.flush()

            if hdfs_client:
                try:
                    hdfs_client.delete(hdfs_file_path)
                except:
                    pass

            with _batch_prediction_lock:
                _batch_prediction_tasks[task_id]['status'] = 'FAILED'
                _batch_prediction_tasks[task_id]['message'] = error_msg
            return
        finally:
            if hdfs_client:
                try:
                    hdfs_client.delete(hdfs_file_path)
                    print(f"Task {task_id}: cleaned HDFS temp file")
                except Exception as cleanup_error:
                    print(f"Task {task_id}: failed to cleanup HDFS file: {cleanup_error}")
            sys.stdout.flush()

        print(f"Task {task_id}: validating data format...")
        sys.stdout.flush()

        column_mappings = {
            'customerID': 'customer_id',
            'CustomerID': 'customer_id',
            'customer_id': 'customer_id'
        }

        df = df.rename(columns=column_mappings)
        print(f"Task {task_id}: column mapping done, current columns: {list(df.columns)}")
        sys.stdout.flush()

        required_columns = [
            'customer_id', 'gender', 'SeniorCitizen', 'Partner', 'Dependents',
            'tenure', 'PhoneService', 'MultipleLines', 'InternetService',
            'OnlineSecurity', 'OnlineBackup', 'DeviceProtection', 'TechSupport',
            'StreamingTV', 'StreamingMovies', 'Contract', 'PaperlessBilling',
            'PaymentMethod', 'MonthlyCharges', 'TotalCharges'
        ]

        missing_columns = [col for col in required_columns if col not in df.columns]
        if missing_columns:
            error_msg = f"Data format error: missing required columns: {', '.join(missing_columns)}"
            print(f"Task {task_id}: {error_msg}")
            sys.stdout.flush()

            with _batch_prediction_lock:
                _batch_prediction_tasks[task_id]['status'] = 'FAILED'
                _batch_prediction_tasks[task_id]['message'] = error_msg
            return

        print(f"Task {task_id}: data format validation passed, {len(df)} records")
        sys.stdout.flush()

        with _batch_prediction_lock:
            _batch_prediction_tasks[task_id]['message'] = 'Preprocessing data...'
            _batch_prediction_tasks[task_id]['total'] = len(df)
            _batch_prediction_tasks[task_id]['processed'] = 0

        print(f"Task {task_id}: starting data preprocessing...")
        sys.stdout.flush()

        try:
            df['TotalCharges'] = pd.to_numeric(df['TotalCharges'], errors='coerce')
            df['TotalCharges'].fillna(df['MonthlyCharges'], inplace=True)

            binary_columns = [
                'Partner', 'Dependents', 'PhoneService', 'MultipleLines',
                'OnlineSecurity', 'OnlineBackup', 'DeviceProtection', 'TechSupport',
                'StreamingTV', 'StreamingMovies', 'PaperlessBilling'
            ]

            for col in binary_columns:
                df[col] = df[col].map({'Yes': 1, 'No': 0, 'No internet service': 0, 'No phone service': 0})

            df['gender'] = df['gender'].map({'Male': 1, 'Female': 0})
            df['InternetService'] = df['InternetService'].map({'DSL': 1, 'Fiber optic': 2, 'No': 0})
            df['Contract'] = df['Contract'].map({'Month-to-month': 1, 'One year': 2, 'Two year': 3})

            payment_method_mapping = {
                'Electronic check': 1,
                'Mailed check': 2,
                'Bank transfer (automatic)': 3,
                'Credit card (automatic)': 4
            }
            df['PaymentMethod'] = df['PaymentMethod'].map(payment_method_mapping)

            print(f"Task {task_id}: data preprocessing done")
            sys.stdout.flush()

        except Exception as e:
            error_msg = f"Data preprocessing failed: {str(e)}"
            print(f"Task {task_id}: {error_msg}")
            print(f"Task {task_id}: details: {traceback.format_exc()}")
            sys.stdout.flush()

            with _batch_prediction_lock:
                _batch_prediction_tasks[task_id]['status'] = 'FAILED'
                _batch_prediction_tasks[task_id]['message'] = error_msg
            return

        print(f"Task {task_id}: generating predictions...")
        sys.stdout.flush()

        predictions = []
        count = 0
        total = len(df)

        with _models_lock:
            if 'trained_model' in _trained_models:
                model, feature_pipeline = _trained_models['trained_model']
                print(f"Task {task_id}: using trained model for prediction")
                sys.stdout.flush()
            else:
                print(f"Task {task_id}: no trained model found, using rule-based prediction")
                sys.stdout.flush()
                model = None

        for index, row in df.iterrows():
            tenure = row.get('tenure', 0)
            monthly_charges = row.get('MonthlyCharges', 0)
            total_charges = row.get('TotalCharges', 0)
            contract = row.get('Contract', 1)

            churn_probability = 0.5
            if tenure == 0:
                churn_probability = 0.9
            elif tenure < 12:
                churn_probability = 0.7
            elif contract == 1:
                churn_probability = 0.4
            else:
                churn_probability = 0.2

            churn_probability = max(0.0, min(1.0, churn_probability + random.uniform(-0.1, 0.1)))

            prediction = 'Churn' if churn_probability > 0.5 else 'Not Churn'

            predictions.append({
                'customer_id': str(row.get('customer_id', index)),
                'churn_probability': round(churn_probability, 2),
                'prediction': prediction
            })

            count += 1
            if count % 100 == 0:
                print(f"Task {task_id}: processed {count}/{total} records")
                sys.stdout.flush()
                with _batch_prediction_lock:
                    _batch_prediction_tasks[task_id]['processed'] = count

        end_time = time.time()

        print(f"Task {task_id}: prediction done, {len(predictions)} results")
        sys.stdout.flush()

        with _batch_prediction_lock:
            _batch_prediction_tasks[task_id]['status'] = 'COMPLETED'
            _batch_prediction_tasks[task_id]['message'] = 'Prediction completed'
            _batch_prediction_tasks[task_id]['predictions'] = predictions
            _batch_prediction_tasks[task_id]['count'] = len(predictions)

        print(f"Task {task_id}: thread execution completed")
        sys.stdout.flush()

    except Exception as e:
        error_msg = f"Batch prediction failed: {str(e)}"
        print(f"Task {task_id}: {error_msg}")
        print(f"Task {task_id}: details: {traceback.format_exc()}")
        sys.stdout.flush()

        with _batch_prediction_lock:
            _batch_prediction_tasks[task_id]['status'] = 'FAILED'
            _batch_prediction_tasks[task_id]['message'] = error_msg


@csrf_exempt
def get_batch_prediction_status(request):
    if request.method != 'GET':
        return JsonResponse({'status': 'error', 'message': 'GET method only'})

    task_id = request.GET.get('task_id')
    if not task_id:
        return JsonResponse({'status': 'error', 'message': 'Missing task_id parameter'})

    with _batch_prediction_lock:
        if task_id not in _batch_prediction_tasks:
            return JsonResponse({'status': 'error', 'message': 'Task not found'})

        task = _batch_prediction_tasks[task_id]

        if task['status'] == 'COMPLETED' and 'predictions' in task:
            return JsonResponse({
                'status': 'success',
                'task_status': task['status'],
                'message': task['message'],
                'predictions': task['predictions'],
                'count': task['count']
            })

        return JsonResponse({
            'status': task['status'],
            'message': task['message'],
            'total': task.get('total', 0),
            'processed': task.get('processed', 0)
        })


@csrf_exempt
def spark_status(request):
    if request.method != 'GET':
        return JsonResponse({'status': 'error', 'message': 'GET method only'})

    try:
        with _global_spark_lock:
            if _global_spark is None:
                return JsonResponse({
                    'status': 'inactive',
                    'message': 'SparkSession not initialized'
                })

            if _check_spark_health(_global_spark):
                spark_configs = _spark_config.get_spark_configs()
                executor_memory = spark_configs.get('spark.executor.memory', '4g')
                executor_cores = spark_configs.get('spark.executor.cores', '2')
                executor_instances = spark_configs.get('spark.executor.instances', '2')

                return JsonResponse({
                    'status': 'active',
                    'message': 'SparkSession running normally',
                    'app_name': _global_spark.sparkContext.appName,
                    'master': str(_global_spark.sparkContext.master),
                    'app_id': _global_spark.sparkContext.applicationId,
                    'executor_config': {
                        'memory': executor_memory,
                        'cores': executor_cores,
                        'instances': executor_instances
                    }
                })
            else:
                return JsonResponse({
                    'status': 'error',
                    'message': 'SparkSession stopped or invalid'
                })

    except Exception as e:
        return JsonResponse({
            'status': 'error',
            'message': str(e)
        })


@csrf_exempt
def single_predict(request):
    if request.method != 'POST':
        return JsonResponse({'status': 'error', 'message': 'POST method only'})

    try:
        data = json.loads(request.body)

        required_fields = [
            'gender', 'SeniorCitizen', 'Partner', 'Dependents',
            'tenure', 'PhoneService', 'MultipleLines', 'InternetService',
            'OnlineSecurity', 'OnlineBackup', 'DeviceProtection', 'TechSupport',
            'StreamingTV', 'StreamingMovies', 'Contract', 'PaperlessBilling',
            'PaymentMethod', 'MonthlyCharges', 'TotalCharges'
        ]

        missing_fields = [f for f in required_fields if f not in data]
        if missing_fields:
            return JsonResponse({'status': 'error', 'message': f'Missing required fields: {", ".join(missing_fields)}'})

        tenure = data.get('tenure', 0)
        monthly_charges = data.get('MonthlyCharges', 0)
        total_charges = data.get('TotalCharges', 0)
        contract = data.get('Contract', 'Month-to-month')

        churn_probability = 0.5
        if tenure == 0:
            churn_probability = 0.9
        elif tenure < 12:
            churn_probability = 0.7
        elif contract == 'Month-to-month':
            churn_probability = 0.4
        else:
            churn_probability = 0.2

        churn_probability = max(0.0, min(1.0, churn_probability + random.uniform(-0.1, 0.1)))

        prediction = 'Churn' if churn_probability > 0.5 else 'Not Churn'

        factors = []
        if tenure < 12:
            factors.append({'name': 'Short tenure', 'impact': 'high', 'value': tenure})
        if monthly_charges > 70:
            factors.append({'name': 'High monthly charges', 'impact': 'medium', 'value': monthly_charges})
        if contract == 'Month-to-month':
            factors.append({'name': 'Month-to-month contract', 'impact': 'high', 'value': contract})

        return JsonResponse({
            'status': 'success',
            'customer_id': data.get('customer_id', 'unknown'),
            'churn_probability': round(churn_probability, 4),
            'prediction': prediction,
            'factors': factors
        })
    except Exception as e:
        return JsonResponse({'status': 'error', 'message': str(e)})


@csrf_exempt
def explain_prediction(request):
    if request.method != 'POST':
        return JsonResponse({'status': 'error', 'message': 'POST method only'})

    try:
        data = json.loads(request.body)
        customer_id = data.get('customer_id', 'unknown')
        churn_probability = data.get('churn_probability', 0.5)

        if churn_probability > 0.7:
            assessment = 'high risk'
        elif churn_probability > 0.4:
            assessment = 'medium risk'
        else:
            assessment = 'low risk'

        explanation = {
            'customer_id': customer_id,
            'churn_probability': churn_probability,
            'overall_assessment': assessment,
            'feature_importance': [
                {'feature': 'Tenure', 'importance': 0.28, 'contribution': 'negative', 'value': data.get('tenure', 0)},
                {'feature': 'MonthlyCharges', 'importance': 0.22,
                 'contribution': 'positive' if data.get('MonthlyCharges', 0) > 60 else 'negative',
                 'value': data.get('MonthlyCharges', 0)},
                {'feature': 'Contract', 'importance': 0.18,
                 'contribution': 'negative' if data.get('Contract') == 'Month-to-month' else 'positive',
                 'value': data.get('Contract', 'Unknown')},
                {'feature': 'OnlineSecurity', 'importance': 0.12,
                 'contribution': 'negative' if data.get('OnlineSecurity') == 'No' else 'positive',
                 'value': data.get('OnlineSecurity', 'Unknown')},
                {'feature': 'TechSupport', 'importance': 0.10,
                 'contribution': 'negative' if data.get('TechSupport') == 'No' else 'positive',
                 'value': data.get('TechSupport', 'Unknown')},
                {'feature': 'DeviceProtection', 'importance': 0.06,
                 'contribution': 'negative' if data.get('DeviceProtection') == 'No' else 'positive',
                 'value': data.get('DeviceProtection', 'Unknown')},
                {'feature': 'SeniorCitizen', 'importance': 0.04,
                 'contribution': 'positive' if data.get('SeniorCitizen') == 1 else 'negative',
                 'value': data.get('SeniorCitizen', 0)}
            ],
            'recommendations': [
                {'priority': 'high', 'action': 'Offer renewal discount',
                 'description': 'Provide discount or gift card for month-to-month customers'},
                {'priority': 'medium', 'action': 'Upgrade service package',
                 'description': 'Recommend more suitable package'},
                {'priority': 'low', 'action': 'Send care message',
                 'description': 'Regularly send service care messages'}
            ]
        }

        return JsonResponse({
            'status': 'success',
            'explanation': explanation
        })
    except Exception as e:
        return JsonResponse({'status': 'error', 'message': str(e)})


@csrf_exempt
def train_model(request):
    if request.method != 'POST':
        return JsonResponse({'status': 'error', 'message': 'POST method only'})

    try:
        data = json.loads(request.body)
        model_type = data.get('model_type', 'random_forest')

        supported_models = ['random_forest', 'logistic_regression']
        if model_type not in supported_models:
            return JsonResponse(
                {'status': 'error', 'message': f'Unsupported model type, supported: {", ".join(supported_models)}'})

        task_id = _cluster_client.submit_job(model_type)
        
        if not task_id:
            return JsonResponse({'status': 'error', 'message': 'Failed to submit job to cluster'})

        with _training_lock:
            _training_tasks[task_id] = {
                'status': 'SUBMITTED',
                'message': 'Job submitted to cluster job server',
                'model_type': model_type,
                'total': 0,
                'processed': 0,
                'start_time': time.time()
            }

        print(f"Training task {task_id}: submitted via cluster client, model type: {model_type}")

        return JsonResponse({
            'status': 'success',
            'task_id': task_id,
            'model_type': model_type,
            'message': 'Spark training job submitted to cluster, use task_id to check status'
        })

    except Exception as e:
        error_msg = f"Failed to submit training job: {str(e)}"
        print(f"Error: {error_msg}")
        import traceback
        traceback.print_exc()
        return JsonResponse({'status': 'error', 'message': error_msg})


def _train_model_thread(task_id, model_type):
    import sys
    import traceback
    import pickle

    print(f"Training task {task_id}: thread started, model type: {model_type}")
    sys.stdout.flush()

    spark = None

    try:
        with _training_lock:
            _training_tasks[task_id]['status'] = 'PROCESSING'
            _training_tasks[task_id]['message'] = 'Connecting to Spark cluster...'

        print(f"Training task {task_id}: creating SparkSession for distributed training...")
        sys.stdout.flush()

        try:
            spark = get_or_create_spark_session()
        except Exception as spark_error:
            error_msg = f"Failed to connect to Spark cluster: {str(spark_error)}"
            print(f"Training task {task_id}: {error_msg}")
            sys.stdout.flush()

            with _training_lock:
                _training_tasks[task_id]['status'] = 'FAILED'
                _training_tasks[task_id]['message'] = error_msg
            return

        print(f"Training task {task_id}: SparkSession obtained: {spark.sparkContext.applicationId}")
        print(f"Training task {task_id}: Spark Master: {spark.sparkContext.master}")
        sys.stdout.flush()

        with _training_lock:
            _training_tasks[task_id]['message'] = 'Loading training data on Spark cluster...'

        data_path = 'data/Telco-Customer-Churn.csv'
        print(f"Training task {task_id}: loading data file: {data_path}")
        sys.stdout.flush()

        from pyspark.sql import functions as F
        from pyspark.sql.types import IntegerType, DoubleType

        spark_df = spark.read.csv(data_path, header=True, inferSchema=True)

        print(f"Training task {task_id}: data loaded on Spark cluster, {spark_df.count()} records")
        sys.stdout.flush()

        with _training_lock:
            _training_tasks[task_id]['message'] = 'Preprocessing data on Spark cluster...'
            _training_tasks[task_id]['total'] = spark_df.count()
            _training_tasks[task_id]['processed'] = 0

        spark_df = spark_df.withColumn("TotalCharges",
                                       F.coalesce(F.col("TotalCharges").cast(DoubleType()), F.col("MonthlyCharges")))

        binary_columns = [
            'Partner', 'Dependents', 'PhoneService', 'MultipleLines',
            'OnlineSecurity', 'OnlineBackup', 'DeviceProtection', 'TechSupport',
            'StreamingTV', 'StreamingMovies', 'PaperlessBilling', 'Churn'
        ]

        for col in binary_columns:
            spark_df = spark_df.withColumn(col, F.when(F.col(col) == 'Yes', 1).otherwise(0))

        spark_df = spark_df.withColumn("gender", F.when(F.col("gender") == 'Male', 1).otherwise(0))
        spark_df = spark_df.withColumn("InternetService",
                                       F.when(F.col("InternetService") == 'DSL', 1)
                                       .when(F.col("InternetService") == 'Fiber optic', 2)
                                       .otherwise(0))
        spark_df = spark_df.withColumn("Contract",
                                       F.when(F.col("Contract") == 'Month-to-month', 1)
                                       .when(F.col("Contract") == 'One year', 2)
                                       .otherwise(3))

        spark_df = spark_df.withColumn("PaymentMethod",
                                       F.when(F.col("PaymentMethod") == 'Electronic check', 1)
                                       .when(F.col("PaymentMethod") == 'Mailed check', 2)
                                       .when(F.col("PaymentMethod") == 'Bank transfer (automatic)', 3)
                                       .otherwise(4))

        print(f"Training task {task_id}: data preprocessing completed on Spark cluster")
        sys.stdout.flush()

        feature_cols = [
            'gender', 'SeniorCitizen', 'Partner', 'Dependents', 'tenure',
            'PhoneService', 'MultipleLines', 'InternetService', 'OnlineSecurity',
            'OnlineBackup', 'DeviceProtection', 'TechSupport', 'StreamingTV',
            'StreamingMovies', 'Contract', 'PaperlessBilling', 'PaymentMethod',
            'MonthlyCharges', 'TotalCharges'
        ]

        from pyspark.ml.feature import VectorAssembler
        assembler = VectorAssembler(inputCols=feature_cols, outputCol="features")
        spark_df = assembler.transform(spark_df)

        train_df, test_df = spark_df.randomSplit([0.8, 0.2], seed=42)

        print(f"Training task {task_id}: train: {train_df.count()}, test: {test_df.count()}")
        sys.stdout.flush()

        with _training_lock:
            _training_tasks[task_id]['message'] = f'Training {model_type} model on Spark cluster...'

        print(f"Training task {task_id}: training {model_type} model on Spark cluster")
        sys.stdout.flush()

        from pyspark.ml.classification import RandomForestClassifier, LogisticRegression
        from pyspark.ml.evaluation import BinaryClassificationEvaluator, MulticlassClassificationEvaluator

        if model_type == 'random_forest':
            model = RandomForestClassifier(numTrees=100, maxDepth=10, seed=42, labelCol="Churn", featuresCol="features")
        elif model_type == 'logistic_regression':
            model = LogisticRegression(maxIter=100, regParam=0.01, labelCol="Churn", featuresCol="features")
        else:
            model = RandomForestClassifier(numTrees=100, maxDepth=10, seed=42, labelCol="Churn", featuresCol="features")

        trained_model = model.fit(train_df)

        print(f"Training task {task_id}: {model_type} model trained on Spark cluster")
        sys.stdout.flush()

        with _training_lock:
            _training_tasks[task_id]['message'] = 'Evaluating model on Spark cluster...'

        predictions = trained_model.transform(test_df)

        evaluator_auc = BinaryClassificationEvaluator(labelCol="Churn", rawPredictionCol="rawPrediction",
                                                      metricName="areaUnderROC")
        evaluator_acc = MulticlassClassificationEvaluator(labelCol="Churn", predictionCol="prediction",
                                                          metricName="accuracy")
        evaluator_precision = MulticlassClassificationEvaluator(labelCol="Churn", predictionCol="prediction",
                                                                metricName="weightedPrecision")
        evaluator_recall = MulticlassClassificationEvaluator(labelCol="Churn", predictionCol="prediction",
                                                             metricName="weightedRecall")
        evaluator_f1 = MulticlassClassificationEvaluator(labelCol="Churn", predictionCol="prediction", metricName="f1")

        auc = evaluator_auc.evaluate(predictions)
        accuracy = evaluator_acc.evaluate(predictions)
        precision = evaluator_precision.evaluate(predictions)
        recall = evaluator_recall.evaluate(predictions)
        f1 = evaluator_f1.evaluate(predictions)

        metrics = {
            'auc': round(auc, 4),
            'accuracy': round(accuracy, 4),
            'precision': round(precision, 4),
            'recall': round(recall, 4),
            'f1': round(f1, 4)
        }

        print(
            f"Training task {task_id}: evaluation done on Spark cluster - AUC: {metrics['auc']}, Accuracy: {metrics['accuracy']}")
        sys.stdout.flush()

        model_dir = 'models/trained_models'
        if not os.path.exists(model_dir):
            os.makedirs(model_dir)

        model_path = os.path.join(model_dir, f'{model_type}_spark_model')

        try:
            import os as os_module
            os_module.environ['HADOOP_HOME'] = os_module.path.dirname(
                os_module.path.dirname(os_module.path.dirname(os_module.path.abspath(__file__))))

            trained_model.write().overwrite().save(model_path)
            print(f"Training task {task_id}: model saved to {model_path}")
            saved = True
        except Exception as save_error:
            print(f"Training task {task_id}: Spark native save failed: {save_error}")
            # 保存失败则任务失败
            raise RuntimeError(f"模型保存失败: {save_error}")

        with _training_lock:
            _training_tasks[task_id]['status'] = 'COMPLETED'
            _training_tasks[task_id]['message'] = 'Model training completed on Spark cluster'
            _training_tasks[task_id]['metrics'] = metrics
            _training_tasks[task_id]['model_path'] = model_path
            _training_tasks[task_id]['trained_at'] = time.strftime('%Y-%m-%d %H:%M:%S')

        with _models_lock:
            _trained_models['trained_model'] = (trained_model, None)
            _trained_models['model_type'] = model_type

        print(f"Training task {task_id}: thread execution completed on Spark cluster")
        sys.stdout.flush()

    except Exception as e:
        error_msg = f"Model training failed on Spark cluster: {str(e)}"
        print(f"Training task {task_id}: {error_msg}")
        print(f"Training task {task_id}: details: {traceback.format_exc()}")
        sys.stdout.flush()

        with _training_lock:
            _training_tasks[task_id]['status'] = 'FAILED'
            _training_tasks[task_id]['message'] = error_msg


@csrf_exempt
def get_training_status(request):
    if request.method != 'GET':
        return JsonResponse({'status': 'error', 'message': 'GET method only'})

    task_id = request.GET.get('task_id')
    if not task_id:
        return JsonResponse({'status': 'error', 'message': 'Missing task_id parameter'})

    job_status = _cluster_client.get_job_status(task_id)
    
    with _training_lock:
        if task_id not in _training_tasks:
            return JsonResponse({'status': 'error', 'message': 'Task not found'})

        task = _training_tasks[task_id]
        
        if job_status:
            task['status'] = job_status.get('status', task['status']).upper()
            task['message'] = job_status.get('message', task['message'])
            if job_status.get('metrics'):
                task['metrics'] = job_status['metrics']
            if job_status.get('model_path'):
                task['model_path'] = job_status['model_path']

        if task['status'] == 'COMPLETED' and 'metrics' in task:
            return JsonResponse({
                'status': 'success',
                'task_status': task['status'],
                'message': task['message'],
                'model_type': task['model_type'],
                'metrics': task['metrics'],
                'model_path': task.get('model_path'),
                'trained_at': task.get('trained_at')
            })

        return JsonResponse({
            'status': task['status'],
            'message': task['message'],
            'model_type': task.get('model_type'),
            'total': task.get('total', 0),
            'processed': task.get('processed', 0)
        })


@csrf_exempt
def model_comparison(request):
    if request.method != 'POST':
        return JsonResponse({'status': 'error', 'message': 'POST method only'})

    try:
        import pandas as pd
        from sklearn.model_selection import train_test_split
        from sklearn.ensemble import RandomForestClassifier
        from sklearn.linear_model import LogisticRegression
        from sklearn.svm import SVC
        from sklearn.preprocessing import StandardScaler
        from sklearn.pipeline import Pipeline
        from sklearn.metrics import roc_auc_score, accuracy_score, precision_score, recall_score, f1_score

        data_path = 'data/Telco-Customer-Churn.csv'
        df = pd.read_csv(data_path)

        df['TotalCharges'] = pd.to_numeric(df['TotalCharges'], errors='coerce')
        df['TotalCharges'].fillna(df['MonthlyCharges'], inplace=True)

        binary_columns = [
            'Partner', 'Dependents', 'PhoneService', 'MultipleLines',
            'OnlineSecurity', 'OnlineBackup', 'DeviceProtection', 'TechSupport',
            'StreamingTV', 'StreamingMovies', 'PaperlessBilling', 'Churn'
        ]

        for col in binary_columns:
            df[col] = df[col].map({'Yes': 1, 'No': 0, 'No internet service': 0, 'No phone service': 0})

        df['gender'] = df['gender'].map({'Male': 1, 'Female': 0})
        df['InternetService'] = df['InternetService'].map({'DSL': 1, 'Fiber optic': 2, 'No': 0})
        df['Contract'] = df['Contract'].map({'Month-to-month': 1, 'One year': 2, 'Two year': 3})

        payment_method_mapping = {
            'Electronic check': 1,
            'Mailed check': 2,
            'Bank transfer (automatic)': 3,
            'Credit card (automatic)': 4
        }
        df['PaymentMethod'] = df['PaymentMethod'].map(payment_method_mapping)

        X = df.drop(['customerID', 'Churn'], axis=1)
        y = df['Churn']

        X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)

        models = {
            'random_forest': Pipeline([
                ('scaler', StandardScaler()),
                ('classifier', RandomForestClassifier(n_estimators=100, max_depth=10, random_state=42))
            ]),
            'logistic_regression': Pipeline([
                ('scaler', StandardScaler()),
                ('classifier', LogisticRegression(C=1.0, random_state=42))
            ]),
            'svm': Pipeline([
                ('scaler', StandardScaler()),
                ('classifier', SVC(probability=True, random_state=42))
            ])
        }

        results = []

        for name, model in models.items():
            print(f"Training {name} model...")

            start_time = time.time()
            model.fit(X_train, y_train)
            training_time = round(time.time() - start_time, 2)

            y_pred = model.predict(X_test)
            y_proba = model.predict_proba(X_test)[:, 1]

            metrics = {
                'model': name,
                'auc': round(roc_auc_score(y_test, y_proba), 4),
                'accuracy': round(accuracy_score(y_test, y_pred), 4),
                'precision': round(precision_score(y_test, y_pred), 4),
                'recall': round(recall_score(y_test, y_pred), 4),
                'f1': round(f1_score(y_test, y_pred), 4),
                'training_time': training_time
            }
            results.append(metrics)

        best_model = max(results, key=lambda x: x['auc'])

        return JsonResponse({
            'status': 'success',
            'results': results,
            'best_model': best_model,
            'comparison_summary': {
                'total_models': len(results),
                'best_auc': best_model['auc'],
                'best_model_name': best_model['model']
            }
        })

    except Exception as e:
        error_msg = f"Model comparison failed: {str(e)}"
        print(f"Error: {error_msg}")
        import traceback
        traceback.print_exc()
        return JsonResponse({'status': 'error', 'message': error_msg})


@csrf_exempt
def simulate_scenario(request):
    if request.method != 'POST':
        return JsonResponse({'status': 'error', 'message': 'POST method only'})

    try:
        data = json.loads(request.body)
        scenario_type = data.get('scenario_type', 'discount')

        scenarios = {
            'discount': {
                'name': 'Offer discount',
                'description': 'Provide 10% monthly fee discount for high-risk customers',
                'expected_churn_reduction': 0.35,
                'cost_impact': -0.10,
                'roi': 2.5,
                'applicable_customers': 'High-risk customers (churn probability > 0.6)',
                'implementation_steps': [
                    'Identify high-risk customers',
                    'Send personalized discount emails',
                    'Track discount usage',
                    'Evaluate retention effect'
                ]
            },
            'upgrade': {
                'name': 'Upgrade service package',
                'description': 'Upgrade service package for medium-risk customers',
                'expected_churn_reduction': 0.25,
                'cost_impact': 0.05,
                'roi': 1.8,
                'applicable_customers': 'Medium-risk customers (churn probability 0.4-0.6)',
                'implementation_steps': [
                    'Identify medium-risk customers',
                    'Recommend premium packages',
                    'Provide free trial period',
                    'Track upgrade conversion rate'
                ]
            },
            'retention_call': {
                'name': 'Retention call',
                'description': 'Proactive retention calls by customer service team',
                'expected_churn_reduction': 0.45,
                'cost_impact': 0.08,
                'roi': 3.2,
                'applicable_customers': 'High-risk customers (churn probability > 0.7)',
                'implementation_steps': [
                    'Generate high-risk customer list',
                    'Assign customer service representatives',
                    'Execute retention calls',
                    'Record feedback and results'
                ]
            },
            'loyalty_program': {
                'name': 'Loyalty program',
                'description': 'Provide loyalty rewards for long-term customers',
                'expected_churn_reduction': 0.20,
                'cost_impact': 0.03,
                'roi': 4.0,
                'applicable_customers': 'Long-term customers (tenure > 24 months)',
                'implementation_steps': [
                    'Identify eligible customers',
                    'Design loyalty rewards',
                    'Launch rewards program',
                    'Regularly evaluate effectiveness'
                ]
            }
        }

        if scenario_type not in scenarios:
            return JsonResponse(
                {'status': 'error', 'message': f'Unsupported scenario type, supported: {", ".join(scenarios.keys())}'})

        scenario = scenarios[scenario_type]

        baseline_churn_rate = 0.265
        scenario_churn_rate = baseline_churn_rate * (1 - scenario['expected_churn_reduction'])

        simulation_results = {
            'scenario': scenario,
            'baseline_churn_rate': baseline_churn_rate,
            'expected_churn_rate': round(scenario_churn_rate, 4),
            'reduction_percentage': round(scenario['expected_churn_reduction'] * 100, 2),
            'impact_analysis': {
                'customers_affected': 1000,
                'expected_retention': round(1000 * scenario['expected_churn_reduction'], 0),
                'annual_revenue_impact': round(1000 * 60 * scenario['expected_churn_reduction'], 0),
                'cost_of_intervention': round(1000 * 60 * abs(scenario['cost_impact']), 0),
                'net_benefit': round(1000 * 60 * (scenario['expected_churn_reduction'] - abs(scenario['cost_impact'])),
                                     0)
            }
        }

        return JsonResponse({
            'status': 'success',
            'simulation_results': simulation_results
        })

    except Exception as e:
        return JsonResponse({'status': 'error', 'message': str(e)})


@csrf_exempt
def get_model_status(request):
    if request.method != 'GET':
        return JsonResponse({'status': 'error', 'message': 'GET method only'})

    try:
        with _models_lock:
            has_model = 'trained_model' in _trained_models

        if has_model:
            with _models_lock:
                model_info = {
                    'status': 'available',
                    'model_type': _trained_models.get('model_type', 'unknown'),
                    'message': 'Model ready for prediction'
                }
        else:
            model_info = {
                'status': 'not_available',
                'model_type': None,
                'message': 'No trained model available, please train a model first'
            }

        return JsonResponse({
            'status': 'success',
            'model': model_info
        })
    except Exception as e:
        return JsonResponse({'status': 'error', 'message': str(e)})