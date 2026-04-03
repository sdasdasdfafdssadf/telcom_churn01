#!/usr/bin/env python3
"""
设置Hadoop环境，下载winutils.exe文件
"""

import os
import sys
import platform
import shutil
import requests
import zipfile

# 检查是否为Windows系统
if platform.system() != 'Windows':
    print("此脚本仅适用于Windows系统")
    sys.exit(1)

def download_winutils():
    """
    下载winutils.exe文件并设置HADOOP_HOME环境变量
    """
    try:
        # 创建hadoop目录
        hadoop_dir = os.path.join(os.getcwd(), 'hadoop')
        bin_dir = os.path.join(hadoop_dir, 'bin')
        
        if not os.path.exists(bin_dir):
            os.makedirs(bin_dir)
        
        # 下载winutils.exe
        winutils_url = "https://github.com/steveloughran/winutils/raw/master/hadoop-3.0.0/bin/winutils.exe"
        winutils_path = os.path.join(bin_dir, 'winutils.exe')
        
        if not os.path.exists(winutils_path):
            print("正在下载winutils.exe...")
            response = requests.get(winutils_url, stream=True)
            with open(winutils_path, 'wb') as f:
                for chunk in response.iter_content(chunk_size=8192):
                    f.write(chunk)
            print("winutils.exe 下载完成")
        else:
            print("winutils.exe 已存在")
        
        # 设置HADOOP_HOME环境变量
        os.environ['HADOOP_HOME'] = hadoop_dir
        print(f"已设置 HADOOP_HOME={hadoop_dir}")
        
        # 也设置hadoop.home.dir系统属性
        import sys
        sys.setrecursionlimit(1000000)
        
        print("Hadoop环境设置完成")
        return True
        
    except Exception as e:
        print(f"设置Hadoop环境失败: {str(e)}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    download_winutils()
