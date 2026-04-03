#!/usr/bin/env python3
"""
测试Spark连接
"""

from pyspark.sql import SparkSession

try:
    print("正在连接Spark集群...")
    spark = SparkSession.builder \
        .appName("TestSparkConnection") \
        .master("spark://192.168.88.101:7077") \
        .config("spark.executor.memory", "2g") \
        .config("spark.cores.max", "4") \
        .getOrCreate()
    print("成功连接到Spark集群")
    
    # 测试简单的Spark操作
    data = [1, 2, 3, 4, 5]
    df = spark.createDataFrame(data, "int")
    print("创建DataFrame成功")
    print("DataFrame内容:")
    df.show()
    
    spark.stop()
    print("Spark会话已关闭")
except Exception as e:
    print(f"Spark连接失败: {str(e)}")
    import traceback
    traceback.print_exc()