#!/usr/bin/env python3
"""
测试pyspark是否可用
"""

import sys

print(f"Python版本: {sys.version}")

# 尝试导入pyspark
try:
    import pyspark
    print(f"pyspark版本: {pyspark.__version__}")
    print("pyspark导入成功！")
except ImportError as e:
    print(f"pyspark导入失败: {e}")
    print("请确保pyspark已正确安装")
