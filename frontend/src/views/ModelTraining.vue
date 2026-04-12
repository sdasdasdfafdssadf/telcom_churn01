<template>
  <div class="model-training">
    <h2 class="text-2xl font-bold mb-6">模型训练</h2>
    
    <el-card class="mb-6">
      <template #header>
        <div class="card-header">
          <el-icon><MagicStick /></el-icon>
          <span>训练新模型</span>
        </div>
      </template>
      
      <el-form @submit.prevent="trainModel" :model="form" label-width="120px">
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="模型名称" required>
              <el-input v-model="form.name" placeholder="请输入模型名称" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="版本号" required>
              <el-input v-model="form.version" placeholder="请输入版本号" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="模型类型" required>
              <el-select v-model="form.model_type" placeholder="请选择模型类型">
                <el-option value="RANDOM_FOREST" label="随机森林" />
                <el-option value="LOGISTIC_REGRESSION" label="逻辑回归" />
                <el-option value="SVM" label="支持向量机" />
                <el-option value="XGBOOST" label="XGBoost" />
                <el-option value="LIGHTGBM" label="LightGBM" />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="训练数据路径 (HDFS)" required>
              <el-input v-model="form.training_data_path" placeholder="请输入HDFS数据路径" />
            </el-form-item>
          </el-col>
          <el-col :span="24">
            <el-form-item label="目标列" required>
              <el-input v-model="form.target_column" placeholder="Churn" />
            </el-form-item>
          </el-col>
          <el-col :span="24">
            <el-form-item label="描述">
              <el-input type="textarea" v-model="form.description" :rows="3" placeholder="模型描述..." />
            </el-form-item>
          </el-col>
          <el-col :span="24" class="text-right">
            <el-button type="primary" :loading="isLoading" @click="trainModel">
              <span v-if="isLoading">训练中...</span>
              <span v-else>开始训练</span>
            </el-button>
            <el-button @click="resetForm" style="margin-left: 10px">
              重置
            </el-button>
          </el-col>
        </el-row>
      </el-form>
    </el-card>
    
    <el-card v-if="trainingResult">
      <template #header>
        <div class="card-header">
          <el-icon><Check /></el-icon>
          <span>训练结果</span>
        </div>
      </template>
      
      <el-descriptions :column="1" border>
        <el-descriptions-item label="模型名称">{{ trainingResult.model.name }}</el-descriptions-item>
        <el-descriptions-item label="版本号">{{ trainingResult.model.version }}</el-descriptions-item>
        <el-descriptions-item label="模型类型">{{ trainingResult.model.model_type_display }}</el-descriptions-item>
        <el-descriptions-item label="状态">
          <el-tag :type="trainingResult.model.status === 'COMPLETED' ? 'success' : trainingResult.model.status === 'FAILED' ? 'danger' : 'warning'">
            {{ trainingResult.model.status_display }}
          </el-tag>
        </el-descriptions-item>
        <el-descriptions-item v-if="trainingResult.performance" label="AUC值">
          <el-tag type="info">{{ trainingResult.performance.auc.toFixed(4) }}</el-tag>
        </el-descriptions-item>
        <el-descriptions-item label="本地缓存路径">{{ trainingResult.model.local_cache_path }}</el-descriptions-item>
        <el-descriptions-item label="HDFS路径">{{ trainingResult.model.hdfs_path }}</el-descriptions-item>
      </el-descriptions>
    </el-card>
  </div>
</template>

<script>
export default {
  name: 'ModelTraining',
  data() {
    return {
      form: {
        name: 'churn_prediction',
        version: '1.0',
        model_type: 'RANDOM_FOREST',
        training_data_path: 'hdfs://192.168.88.101:9870/user/telco/data/Telco-Customer-Churn.csv',
        target_column: 'Churn',
        description: '电信客户流失预测模型'
      },
      isLoading: false,
      trainingResult: null
    }
  },
  data() {
    return {
      form: {
        name: 'churn_prediction',
        version: '1.0',
        model_type: 'RANDOM_FOREST',
        training_data_path: 'hdfs://192.168.88.101:9870/user/telco/data/Telco-Customer-Churn.csv',
        target_column: 'Churn',
        description: '电信客户流失预测模型'
      },
      isLoading: false,
      trainingResult: null,
      pollingInterval: null,
      taskId: null
    }
  },
  methods: {
    async trainModel() {
      this.isLoading = true
      this.trainingResult = null
      this.taskId = null
      
      try {
        // 转换模型类型格式
        const modelTypeMap = {
          'RANDOM_FOREST': 'random_forest',
          'LOGISTIC_REGRESSION': 'logistic_regression',
          'SVM': 'svm',
          'XGBOOST': 'xgboost',
          'LIGHTGBM': 'lightgbm'
        }
        
        const requestData = {
          model_type: modelTypeMap[this.form.model_type]
        }
        
        const response = await fetch('http://localhost:8000/api/prediction/train/', {
          method: 'POST',
          headers: {
            'Content-Type': 'application/json'
          },
          body: JSON.stringify(requestData)
        });
        
        const data = await response.json()
        
        if (data.status === 'success') {
          this.taskId = data.task_id
          this.$message({
            message: data.message || '模型训练任务已启动',
            type: 'success'
          })
          
          // 开始轮询任务状态
          this.startPolling()
        } else {
          this.$message({
            message: data.message || '训练失败',
            type: 'error'
          })
          this.isLoading = false
        }
      } catch (error) {
        console.error('训练模型失败:', error)
        this.$message({
          message: '训练失败，请检查网络连接',
          type: 'error'
        })
        this.isLoading = false
      }
    },
    startPolling() {
      // 每3秒轮询一次任务状态
      this.pollingInterval = setInterval(async () => {
        try {
          const response = await fetch(`http://localhost:8000/api/prediction/training_status/?task_id=${this.taskId}`)
          const data = await response.json()
          
          if (data.status === 'success') {
            if (data.task_status === 'COMPLETED') {
              // 训练完成
              this.stopPolling()
              this.isLoading = false
              
              // 转换后端返回的数据格式为前端期望的格式
              const modelTypeDisplayMap = {
                'random_forest': '随机森林',
                'logistic_regression': '逻辑回归',
                'svm': '支持向量机',
                'xgboost': 'XGBoost',
                'lightgbm': 'LightGBM'
              }
              
              this.trainingResult = {
                model: {
                  name: `模型_${data.model_type}`,
                  version: '1.0',
                  model_type: data.model_type,
                  model_type_display: modelTypeDisplayMap[data.model_type] || data.model_type,
                  status: 'COMPLETED',
                  status_display: '已完成',
                  local_cache_path: 'models/spark_model',
                  hdfs_path: '/user/telco/models'
                },
                performance: data.result.performance
              }
              
              this.$message({
                message: '模型训练成功',
                type: 'success'
              })
            } else if (data.task_status === 'FAILED') {
              // 训练失败
              this.stopPolling()
              this.isLoading = false
              
              this.$message({
                message: `训练失败: ${data.error}`,
                type: 'error'
              })
            } else if (data.task_status === 'TRAINING') {
              // 训练中，更新状态
              console.log('训练中...')
            }
          }
        } catch (error) {
          console.error('获取训练状态失败:', error)
        }
      }, 3000)
    },
    stopPolling() {
      if (this.pollingInterval) {
        clearInterval(this.pollingInterval)
        this.pollingInterval = null
      }
    },
    beforeUnmount() {
      // 组件销毁时停止轮询
      this.stopPolling()
    },

    resetForm() {
      this.form = {
        name: 'churn_prediction',
        version: '1.0',
        model_type: 'RANDOM_FOREST',
        training_data_path: 'hdfs://192.168.88.101:9870/user/telco/data/Telco-Customer-Churn.csv',
        target_column: 'Churn',
        description: '电信客户流失预测模型'
      }
      this.trainingResult = null
    }
  }
}
</script>

<style scoped>
.model-training {
  padding: 0;
}

.card-header {
  display: flex;
  align-items: center;
  gap: 8px;
}

.text-right {
  text-align: right;
}
</style>