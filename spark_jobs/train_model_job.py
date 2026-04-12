#!/usr/bin/env python3
"""
Spark 训练作业 - 独立运行在集群内部

使用方式：
spark-submit --master spark://node1:7077 train_model_job.py --model_type random_forest --output_path hdfs://node1:8020/models/
"""
import argparse
import json
import os
import sys
import time
from datetime import datetime

def main():
    parser = argparse.ArgumentParser(description='Spark Training Job')
    parser.add_argument('--model_type', type=str, default='random_forest', 
                        choices=['random_forest', 'logistic_regression'],
                        help='Type of model to train')
    parser.add_argument('--input_path', type=str, default='data/Telco-Customer-Churn.csv',
                        help='Input data path')
    parser.add_argument('--output_path', type=str, default='models/trained_models',
                        help='Output model path')
    parser.add_argument('--task_id', type=str, default=None,
                        help='Task ID for tracking')
    args = parser.parse_args()

    task_id = args.task_id or f"spark_train_{int(time.time())}"
    results = {
        'task_id': task_id,
        'model_type': args.model_type,
        'status': 'running',
        'start_time': datetime.now().isoformat(),
        'metrics': {},
        'error': None
    }

    try:
        print(f"[{task_id}] Starting Spark training job...")
        print(f"[{task_id}] Model type: {args.model_type}")
        print(f"[{task_id}] Input path: {args.input_path}")

        from pyspark.sql import SparkSession
        from pyspark.sql import functions as F
        from pyspark.sql.types import IntegerType, DoubleType
        from pyspark.ml.feature import VectorAssembler
        from pyspark.ml.classification import RandomForestClassifier, LogisticRegression
        from pyspark.ml.evaluation import BinaryClassificationEvaluator, MulticlassClassificationEvaluator

        spark = SparkSession.builder \
            .appName(f"telcom-churn-training-{task_id[:8]}") \
            .config("spark.serializer", "org.apache.spark.serializer.KryoSerializer") \
            .config("spark.kryoserializer.buffer.max", "512m") \
            .config("spark.network.timeout", "600s") \
            .config("spark.executor.heartbeatInterval", "60s") \
            .getOrCreate()
        
        spark.sparkContext.setLogLevel("WARN")
        
        print(f"[{task_id}] SparkSession created: {spark.sparkContext.applicationId}")
        print(f"[{task_id}] Spark Master: {spark.sparkContext.master}")

        print(f"[{task_id}] Loading data...")
        spark_df = spark.read.csv(args.input_path, header=True, inferSchema=True)
        record_count = spark_df.count()
        print(f"[{task_id}] Loaded {record_count} records")

        print(f"[{task_id}] Preprocessing data...")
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

        feature_cols = [
            'gender', 'SeniorCitizen', 'Partner', 'Dependents', 'tenure',
            'PhoneService', 'MultipleLines', 'InternetService', 'OnlineSecurity',
            'OnlineBackup', 'DeviceProtection', 'TechSupport', 'StreamingTV',
            'StreamingMovies', 'Contract', 'PaperlessBilling', 'PaymentMethod',
            'MonthlyCharges', 'TotalCharges'
        ]

        assembler = VectorAssembler(inputCols=feature_cols, outputCol="features")
        spark_df = assembler.transform(spark_df)

        train_df, test_df = spark_df.randomSplit([0.8, 0.2], seed=42)
        print(f"[{task_id}] Train: {train_df.count()}, Test: {test_df.count()}")

        print(f"[{task_id}] Training {args.model_type} model...")
        if args.model_type == 'random_forest':
            model = RandomForestClassifier(numTrees=100, maxDepth=10, seed=42, 
                                         labelCol="Churn", featuresCol="features")
        else:
            model = LogisticRegression(maxIter=100, regParam=0.01, 
                                      labelCol="Churn", featuresCol="features")

        trained_model = model.fit(train_df)
        print(f"[{task_id}] Model trained")

        print(f"[{task_id}] Evaluating model...")
        predictions = trained_model.transform(test_df)

        evaluator_auc = BinaryClassificationEvaluator(labelCol="Churn", 
                                                      rawPredictionCol="rawPrediction", 
                                                      metricName="areaUnderROC")
        evaluator_acc = MulticlassClassificationEvaluator(labelCol="Churn", 
                                                          predictionCol="prediction", 
                                                          metricName="accuracy")
        evaluator_precision = MulticlassClassificationEvaluator(labelCol="Churn", 
                                                               predictionCol="prediction", 
                                                               metricName="weightedPrecision")
        evaluator_recall = MulticlassClassificationEvaluator(labelCol="Churn", 
                                                            predictionCol="prediction", 
                                                            metricName="weightedRecall")
        evaluator_f1 = MulticlassClassificationEvaluator(labelCol="Churn", 
                                                         predictionCol="prediction", 
                                                         metricName="f1")

        metrics = {
            'auc': round(evaluator_auc.evaluate(predictions), 4),
            'accuracy': round(evaluator_acc.evaluate(predictions), 4),
            'precision': round(evaluator_precision.evaluate(predictions), 4),
            'recall': round(evaluator_recall.evaluate(predictions), 4),
            'f1': round(evaluator_f1.evaluate(predictions), 4)
        }
        
        print(f"[{task_id}] Evaluation done - AUC: {metrics['auc']}, Accuracy: {metrics['accuracy']}")

        model_path = os.path.join(args.output_path, f"{args.model_type}_model_{task_id[:8]}")
        try:
            trained_model.write().overwrite().save(model_path)
            print(f"[{task_id}] Model saved to {model_path}")
        except Exception as save_error:
            print(f"[{task_id}] Failed to save model: {save_error}")
            model_path = None

        spark.stop()

        results['status'] = 'completed'
        results['end_time'] = datetime.now().isoformat()
        results['metrics'] = metrics
        results['model_path'] = model_path
        results['app_id'] = spark.sparkContext.applicationId if 'spark' in dir() else None

        print(f"[{task_id}] Job completed successfully")

    except Exception as e:
        error_msg = str(e)
        print(f"[{task_id}] Error: {error_msg}")
        import traceback
        traceback.print_exc()
        
        results['status'] = 'failed'
        results['end_time'] = datetime.now().isoformat()
        results['error'] = error_msg

    finally:
        output_file = f"/tmp/spark_job_result_{task_id}.json"
        with open(output_file, 'w') as f:
            json.dump(results, f, indent=2)
        print(f"[{task_id}] Results written to {output_file}")

        print(json.dumps(results, indent=2))
        sys.exit(0 if results['status'] == 'completed' else 1)

if __name__ == "__main__":
    main()