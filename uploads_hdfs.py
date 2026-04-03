import os
from hdfs import InsecureClient
from hdfs.util import HdfsError


def upload_to_hdfs():
    """上传文件到HDFS"""
    print("开始执行HDFS文件上传任务...")

    # 配置参数（建议放在配置文件中）
    local_file_path = os.path.join('data', 'Telco-Customer-Churn.csv')
    hdfs_host = 'node1'
    hdfs_port = 9870  # WebHDFS端口
    hdfs_user = 'hadoop'  # HDFS用户
    hdfs_target_dir = f'/user/{hdfs_user}'
    hdfs_target_file = f'{hdfs_target_dir}/Telco-Customer-Churn.csv'

    # 检查本地文件
    if not os.path.exists(local_file_path):
        print(f"错误：本地文件 {local_file_path} 不存在")
        print(f"当前工作目录：{os.getcwd()}")
        return False

    file_size = os.path.getsize(local_file_path)
    print(f"本地文件存在：{local_file_path} (大小：{file_size} 字节)")

    # 连接HDFS
    try:
        # 创建HDFS客户端
        hdfs_client = InsecureClient(
            f'http://{hdfs_host}:{hdfs_port}',
            user=hdfs_user
        )

        # 测试连接
        hdfs_client.list('/')
        print(f"HDFS连接成功，当前用户：{hdfs_user}")

        # 创建目标目录（如果不存在）
        try:
            if not hdfs_client.content(hdfs_target_dir, strict=False):
                hdfs_client.makedirs(hdfs_target_dir)
                print(f"创建HDFS目录：{hdfs_target_dir}")
            else:
                print(f"HDFS目录已存在：{hdfs_target_dir}")
        except HdfsError as e:
            print(f"处理目录时出现错误：{str(e)}")

        # 检查文件是否已存在
        if hdfs_client.content(hdfs_target_file, strict=False):
            print(f"文件已存在，将被覆盖：{hdfs_target_file}")

        # 上传文件
        print(f"正在上传文件...")
        hdfs_client.upload(
            hdfs_target_file,
            local_file_path,
            overwrite=True,
            n_threads=1  # 单线程上传，避免并发问题
        )

        # 验证上传
        file_info = hdfs_client.status(hdfs_target_file, strict=False)
        if file_info:
            print(f"✓ 文件上传成功！")
            print(f"  HDFS路径：{hdfs_target_file}")
            print(f"  文件大小：{file_info.get('length', 0)} 字节")
            print(f"  所有者：{file_info.get('owner', 'N/A')}")
            print(f"  权限：{file_info.get('permission', 'N/A')}")
            return True
        else:
            print("✗ 文件上传失败：HDFS中未找到文件")
            return False

    except HdfsError as e:
        print(f"HDFS错误：{str(e)}")
        print("请检查：")
        print("  1. HDFS服务是否正常运行")
        print("  2. WebHDFS端口是否正确（通常为9870或50070）")
        print("  3. 防火墙设置是否允许连接")
        return False
    except Exception as e:
        print(f"上传过程中出现错误：{str(e)}")
        import traceback
        traceback.print_exc()
        return False


def list_hdfs_files(hdfs_path='/'):
    """列出HDFS目录内容（辅助函数）"""
    try:
        hdfs_client = InsecureClient('http://node1:9870')
        files = hdfs_client.list(hdfs_path)
        print(f"HDFS目录 {hdfs_path} 内容：")
        for file in files:
            print(f"  - {file}")
        return files
    except Exception as e:
        print(f"列出目录失败：{str(e)}")
        return []


if __name__ == "__main__":
    success = upload_to_hdfs()
    if success:
        print("\n任务完成！")
    else:
        print("\n任务失败，请检查错误信息。")