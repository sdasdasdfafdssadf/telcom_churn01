from pyspark.sql import SparkSession
from pyspark.sql.functions import from_json, col, expr
from pyspark.sql.types import StructType, StructField, StringType, DoubleType, IntegerType
import time

class RealTimeProcessor:
    def __init__(self, master="spark://node1:7077"):
        try:
            # 尝试连接到集群
            self.spark = SparkSession.builder \
                .appName("TelcoChurnRealTime") \
                .master(master) \
                .config("spark.streaming.stopGracefullyOnShutdown", "true") \
                .getOrCreate()
            print(f"成功连接到Spark集群: {master}")
        except Exception as e:
            # 如果连接失败，使用本地模式
            print(f"无法连接到Spark集群，使用本地模式: {str(e)}")
            self.spark = SparkSession.builder \
                .appName("TelcoChurnRealTimeLocal") \
                .master("local[*]") \
                .config("spark.streaming.stopGracefullyOnShutdown", "true") \
                .getOrCreate()
        self.model = None
    
    def load_model(self, model_path):
        """加载预训练模型"""
        from pyspark.ml import PipelineModel
        self.model = PipelineModel.load(model_path)
        print(f"模型已加载: {model_path}")
        return self.model
    
    def create_kafka_stream(self, bootstrap_servers, topic):
        """创建Kafka流"""
        return self.spark.readStream \
            .format("kafka") \
            .option("kafka.bootstrap.servers", bootstrap_servers) \
            .option("subscribe", topic) \
            .option("startingOffsets", "latest") \
            .load()
    
    def process_stream(self, kafka_stream):
        """处理流数据"""
        # 定义数据结构
        schema = StructType([
            StructField("customerID", StringType()),
            StructField("gender", StringType()),
            StructField("SeniorCitizen", IntegerType()),
            StructField("Partner", StringType()),
            StructField("Dependents", StringType()),
            StructField("tenure", IntegerType()),
            StructField("PhoneService", StringType()),
            StructField("MultipleLines", StringType()),
            StructField("InternetService", StringType()),
            StructField("OnlineSecurity", StringType()),
            StructField("OnlineBackup", StringType()),
            StructField("DeviceProtection", StringType()),
            StructField("TechSupport", StringType()),
            StructField("StreamingTV", StringType()),
            StructField("StreamingMovies", StringType()),
            StructField("Contract", StringType()),
            StructField("PaperlessBilling", StringType()),
            StructField("PaymentMethod", StringType()),
            StructField("MonthlyCharges", DoubleType()),
            StructField("TotalCharges", DoubleType())
        ])
        
        # 处理Kafka消息
        processed_stream = kafka_stream \
            .selectExpr("CAST(value AS STRING)") \
            .select(from_json(col("value"), schema).alias("data")) \
            .select("data.*")
        
        # 添加特征工程
        processed_stream = processed_stream \
            .withColumn("TenureGroup", 
                       expr("CASE WHEN tenure < 12 THEN 'Short' WHEN tenure < 36 THEN 'Medium' ELSE 'Long' END")) \
            .withColumn("MonthlyChargesGroup", 
                       expr("CASE WHEN MonthlyCharges < 30 THEN 'Low' WHEN MonthlyCharges < 60 THEN 'Medium' ELSE 'High' END"))
        
        return processed_stream
    
    def predict_stream(self, processed_stream):
        """对流数据进行预测"""
        if not self.model:
            raise ValueError("模型未加载，请先调用load_model方法")
        
        # 使用模型进行预测
        predictions = self.model.transform(processed_stream)
        
        # 选择需要的列
        result_stream = predictions.select(
            "customerID",
            "prediction",
            expr("probability[1] as churn_probability"),
            expr("CASE WHEN prediction = 1.0 THEN 'Churn' ELSE 'No Churn' END as prediction_label")
        )
        
        return result_stream
    
    def write_stream(self, result_stream, output_mode="append", checkpoint_location="./checkpoints"):
        """写入流结果"""
        query = result_stream.writeStream \
            .outputMode(output_mode) \
            .format("console") \
            .option("checkpointLocation", checkpoint_location) \
            .start()
        
        return query
    
    def run_realtime_prediction(self, bootstrap_servers="localhost:9092", topic="customer_data", model_path="./models/random_forest_model"):
        """运行实时预测"""
        print("启动实时预测服务...")
        
        # 加载模型
        self.load_model(model_path)
        
        # 创建Kafka流
        kafka_stream = self.create_kafka_stream(bootstrap_servers, topic)
        
        # 处理流数据
        processed_stream = self.process_stream(kafka_stream)
        
        # 进行预测
        result_stream = self.predict_stream(processed_stream)
        
        # 写入结果
        query = self.write_stream(result_stream)
        
        print("实时预测服务已启动，正在监听Kafka主题...")
        
        # 等待查询结束
        query.awaitTermination()
    
    def simulate_realtime_data(self, bootstrap_servers="localhost:9092", topic="customer_data", interval=5):
        """模拟实时数据生成"""
        try:
            from kafka import KafkaProducer
            import json
            import random
            
            producer = KafkaProducer(
                bootstrap_servers=bootstrap_servers,
                value_serializer=lambda v: json.dumps(v).encode('utf-8')
            )
            
            print("开始模拟实时数据...")
            
            # 模拟数据模板
            base_data = {
                "customerID": "",
                "gender": random.choice(["Male", "Female"]),
                "SeniorCitizen": random.choice([0, 1]),
                "Partner": random.choice(["Yes", "No"]),
                "Dependents": random.choice(["Yes", "No"]),
                "tenure": random.randint(1, 72),
                "PhoneService": random.choice(["Yes", "No"]),
                "MultipleLines": random.choice(["Yes", "No", "No phone service"]),
                "InternetService": random.choice(["DSL", "Fiber optic", "No"]),
                "OnlineSecurity": random.choice(["Yes", "No", "No internet service"]),
                "OnlineBackup": random.choice(["Yes", "No", "No internet service"]),
                "DeviceProtection": random.choice(["Yes", "No", "No internet service"]),
                "TechSupport": random.choice(["Yes", "No", "No internet service"]),
                "StreamingTV": random.choice(["Yes", "No", "No internet service"]),
                "StreamingMovies": random.choice(["Yes", "No", "No internet service"]),
                "Contract": random.choice(["Month-to-month", "One year", "Two year"]),
                "PaperlessBilling": random.choice(["Yes", "No"]),
                "PaymentMethod": random.choice(["Electronic check", "Mailed check", "Bank transfer (automatic)", "Credit card (automatic)"]),
                "MonthlyCharges": round(random.uniform(20, 120), 2),
                "TotalCharges": round(random.uniform(20, 8000), 2)
            }
            
            count = 1
            while True:
                # 生成唯一的客户ID
                data = base_data.copy()
                data["customerID"] = f"C{count:06d}"
                
                # 发送数据到Kafka
                producer.send(topic, value=data)
                print(f"发送数据: {data['customerID']}")
                
                count += 1
                time.sleep(interval)
                
        except ImportError:
            print("Kafka库未安装，请运行: pip install kafka-python")
        except Exception as e:
            print(f"模拟数据时出错: {str(e)}")


if __name__ == "__main__":
    # 示例用法
    processor = RealTimeProcessor()
    
    # 启动实时预测服务
    # processor.run_realtime_prediction()
    
    # 或者模拟实时数据
    # processor.simulate_realtime_data()
