#!/bin/bash
# 部署大数据代码到Spark集群

echo "=== 部署大数据代码到集群 ==="

# 配置
CLUSTER_NODES=("node1" "node2" "node3")
SPARK_HOME="/export/server/spark"
HDFS_BASE="/telcom_churn"
LOCAL_SPARK_JOBS="./spark_jobs"
LOCAL_DATA="./data"

echo "1. 创建HDFS目录..."
hdfs dfs -mkdir -p ${HDFS_BASE}/jobs
hdfs dfs -mkdir -p ${HDFS_BASE}/data
hdfs dfs -mkdir -p ${HDFS_BASE}/models

echo "2. 上传Spark作业到HDFS..."
hdfs dfs -put -f ${LOCAL_SPARK_JOBS}/train_model_job.py ${HDFS_BASE}/jobs/

echo "3. 上传数据到HDFS..."
hdfs dfs -put -f ${LOCAL_DATA}/Telco-Customer-Churn.csv ${HDFS_BASE}/data/

echo "4. 复制作业服务到集群节点..."
for node in "${CLUSTER_NODES[@]}"; do
    echo "   复制到 ${node}..."
    scp -r ${LOCAL_SPARK_JOBS}/ hadoop@${node}:~/telcom_churn/
done

echo "5. 在node1上启动作业服务..."
ssh hadoop@node1 "cd ~/telcom_churn/spark_jobs && nohup python cluster_job_server.py --host 0.0.0.0 --port 5000 > ~/telcom_churn/job_server.log 2>&1 &"

sleep 3

echo "6. 检查服务状态..."
curl -s http://node1:5000/health || echo "服务启动检查失败"

echo ""
echo "=== 部署完成 ==="
echo ""
echo "集群服务地址: http://node1:5000"
echo "HDFS作业路径: ${HDFS_BASE}/jobs/"
echo "HDFS数据路径: ${HDFS_BASE}/data/"
echo "日志文件: ~/telcom_churn/job_server.log"