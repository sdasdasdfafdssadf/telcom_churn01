from pyspark.sql import SparkSession
import time

print("正在创建 SparkSession...")
spark = SparkSession.builder \
    .appName("test_driver") \
    .master("spark://node1:7077") \
    .config("spark.driver.host", "192.168.88.1") \
    .config("spark.driver.bindAddress", "0.0.0.0") \
    .config("spark.driver.port", "0") \
    .config("spark.executor.memory", "1g") \
    .config("spark.executor.cores", "1") \
    .config("spark.executor.instances", "1") \
    .getOrCreate()

print("Application ID:", spark.sparkContext.applicationId)
print("Driver UI:", spark.sparkContext.uiWebUrl())
print("SparkSession 创建成功！按 Enter 键停止...")
input()
spark.stop()