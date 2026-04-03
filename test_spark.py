#!/usr/bin/env python3
"""
测试Spark连接和数据加载
"""

import os
import sys

# 添加项目根目录到Python路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from spark_processing.data_processor import DataProcessor

def test_spark_connection():
    """测试Spark连接"""
    print("开始测试Spark连接...")
    
    try:
        # 创建DataProcessor实例，使用本地模式
        processor = DataProcessor(local_mode=True, use_pool=False)
        print("DataProcessor创建成功")
        
        # 测试Spark会话
        spark = processor.spark
        print(f"Spark会话创建成功，版本: {spark.version}")
        
        # 测试数据加载
        file_path = "data/Telco-Customer-Churn.csv"
        print(f"尝试加载数据文件: {file_path}")
        
        df = processor.load_data(file_path)
        print(f"数据加载成功，行数: {df.count()}")
        print(f"列数: {len(df.columns)}")
        print("列名:", df.columns)
        
        # 测试数据处理
        cleaned_df = processor.clean_data(df)
        print("数据清洗成功")
        
        processed_df = processor.feature_engineering(cleaned_df)
        print("特征工程成功")
        
        print("\n测试完成，所有操作成功！")
        
    except Exception as e:
        print(f"测试失败: {e}")
        import traceback
        traceback.print_exc()
    finally:
        if 'processor' in locals():
            processor.release()

if __name__ == "__main__":
    test_spark_connection()
