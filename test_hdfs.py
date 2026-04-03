from hdfs import InsecureClient

print("测试HDFS连接...")
try:
    client = InsecureClient('http://node1:9870')
    print("连接成功！")
    
    # 测试列出根目录
    print("列出HDFS根目录:")
    files = client.list('/')
    print(files)
    
except Exception as e:
    print(f"错误：{str(e)}")
    import traceback
    traceback.print_exc()
