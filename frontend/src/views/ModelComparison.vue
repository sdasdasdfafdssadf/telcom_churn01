<template>
  <div class="model-comparison-container">
    <el-header>
      <div class="header-left">
        <h1>电信客户流失预测系统</h1>
      </div>
      <div class="header-right">
        <el-dropdown>
          <span class="user-info">
            {{ user.username }} <el-icon><ArrowDown /></el-icon>
          </span>
          <template #dropdown>
            <el-dropdown-menu>
              <el-dropdown-item @click="$router.push('/profile')">个人资料</el-dropdown-item>
              <el-dropdown-item @click="handleLogout">退出登录</el-dropdown-item>
            </el-dropdown-menu>
          </template>
        </el-dropdown>
      </div>
    </el-header>
    <el-container>
      <el-aside width="200px">
        <el-menu :default-active="activeMenu" class="sidebar-menu">
          <el-menu-item index="dashboard" @click="$router.push('/')">
            <el-icon><House /></el-icon>
            <span>首页</span>
          </el-menu-item>
          <el-menu-item index="prediction" @click="$router.push('/prediction')">
            <el-icon><DataAnalysis /></el-icon>
            <span>模型预测</span>
          </el-menu-item>
          <el-menu-item index="model-comparison" @click="$router.push('/model-comparison')">
            <el-icon><DataLine /></el-icon>
            <span>模型对比</span>
          </el-menu-item>
          <el-menu-item index="intervention" @click="$router.push('/intervention')">
            <el-icon><MagicStick /></el-icon>
            <span>干预分析</span>
          </el-menu-item>
          <el-menu-item index="data" @click="$router.push('/data')">
            <el-icon><Collection /></el-icon>
            <span>数据管理</span>
          </el-menu-item>
          <el-menu-item index="users" @click="$router.push('/users')" v-if="user.role === 'admin'">
            <el-icon><UserFilled /></el-icon>
            <span>用户管理</span>
          </el-menu-item>
        </el-menu>
      </el-aside>
      <el-main>
        <div class="model-comparison-content">
          <el-card class="page-title-card">
            <template #header>
              <div class="card-header">
                <el-icon><DataAnalysis /></el-icon>
                <span>模型对比分析</span>
              </div>
            </template>
            <p class="page-description">比较不同模型的参数、性能和效率，选择最适合的模型</p>
          </el-card>

          <el-row :gutter="20" style="margin-top: 20px;">
            <!-- 模型性能对比 -->
            <el-col :span="24">
              <el-card class="chart-card">
                <template #header>
                  <div class="card-header">
                    <el-icon><TrendCharts /></el-icon>
                    <span>模型性能对比</span>
                  </div>
                </template>
                <div ref="performanceChart" class="chart-container"></div>
              </el-card>
            </el-col>
          </el-row>

          <el-row :gutter="20" style="margin-top: 20px;">
            <!-- AUC曲线对比 -->
            <el-col :span="24">
              <el-card class="chart-card">
                <template #header>
                  <div class="card-header">
                    <el-icon><TrendCharts /></el-icon>
                    <span>AUC曲线对比（ROC曲线）</span>
                  </div>
                </template>
                <div ref="aucChart" class="chart-container"></div>
              </el-card>
            </el-col>
          </el-row>

          <el-row :gutter="20" style="margin-top: 20px;">
            <!-- 模型训练和推理时间 -->
            <el-col :span="12">
              <el-card class="chart-card">
                <template #header>
                  <div class="card-header">
                    <el-icon><Timer /></el-icon>
                    <span>训练和推理时间</span>
                  </div>
                </template>
                <div ref="timeChart" class="chart-container"></div>
              </el-card>
            </el-col>
            <!-- 模型参数对比 -->
            <el-col :span="12">
              <el-card class="chart-card">
                <template #header>
                  <div class="card-header">
                    <el-icon><Setting /></el-icon>
                    <span>模型参数对比</span>
                  </div>
                </template>
                <div ref="paramsChart" class="chart-container"></div>
              </el-card>
            </el-col>
          </el-row>

          <!-- 模型详细参数表格 -->
          <el-row :gutter="20" style="margin-top: 20px;">
            <el-col :span="24">
              <el-card class="table-card">
                <template #header>
                  <div class="card-header">
                    <el-icon><Document /></el-icon>
                    <span>模型详细参数</span>
                  </div>
                </template>
                <el-table :data="models" style="width: 100%">
                  <el-table-column prop="model_type" label="模型类型" width="180"></el-table-column>
                  <el-table-column label="参数" width="300">
                    <template #default="scope">
                      <el-popover
                        placement="top"
                        width="400"
                        trigger="click"
                      >
                        <template #reference>
                          <el-button type="primary" size="small">查看参数</el-button>
                        </template>
                        <div v-for="(value, key) in scope.row.params" :key="key" class="param-item">
                          <span class="param-key">{{ key }}:</span>
                          <span class="param-value">{{ value }}</span>
                        </div>
                      </el-popover>
                    </template>
                  </el-table-column>
                  <el-table-column label="性能指标" width="300">
                    <template #default="scope">
                      <div>
                        <div>准确率: {{ (scope.row.performance.accuracy * 100).toFixed(2) }}%</div>
                        <div>精确率: {{ (scope.row.performance.precision * 100).toFixed(2) }}%</div>
                        <div>召回率: {{ (scope.row.performance.recall * 100).toFixed(2) }}%</div>
                        <div>F1分数: {{ (scope.row.performance.f1_score * 100).toFixed(2) }}%</div>
                        <div>AUC: {{ (scope.row.performance.auc * 100).toFixed(2) }}%</div>
                      </div>
                    </template>
                  </el-table-column>
                  <el-table-column label="训练时间(秒)" width="150">
                    <template #default="scope">
                      {{ scope.row.training_time.toFixed(1) }}
                    </template>
                  </el-table-column>
                  <el-table-column label="推理时间(秒)" width="150">
                    <template #default="scope">
                      {{ scope.row.inference_time.toFixed(2) }}
                    </template>
                  </el-table-column>
                </el-table>
              </el-card>
            </el-col>
          </el-row>
        </div>
      </el-main>
    </el-container>
  </div>
</template>

<script>
import * as echarts from 'echarts'
import axios from 'axios'

export default {
  name: 'ModelComparison',
  data() {
    return {
      user: {
        username: '',
        role: ''
      },
      models: [],
      charts: {}
    }
  },
  computed: {
    activeMenu() {
      const path = this.$route.path
      if (path === '/') return 'dashboard'
      if (path === '/prediction') return 'prediction'
      if (path === '/model-comparison') return 'model-comparison'
      if (path === '/intervention') return 'intervention'
      if (path === '/data') return 'data'
      if (path === '/users') return 'users'
      return ''
    }
  },
  mounted() {
    this.loadUserInfo()
    this.fetchModelComparisonData()
  },
  methods: {
    loadUserInfo() {
      const userStr = localStorage.getItem('user')
      if (userStr) {
        try {
          const userData = JSON.parse(userStr)
          this.user = {
            username: userData.username || '未知用户',
            role: userData.role || 'user'
          }
        } catch (error) {
          console.error('解析用户信息失败:', error)
        }
      }
    },
    handleLogout() {
      localStorage.removeItem('token')
      localStorage.removeItem('user')
      this.$router.push('/login')
    },
    fetchModelComparisonData() {
      // 从后端API获取模型对比数据
      const apiBaseUrl = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000/api'
      axios.get(`${apiBaseUrl}/prediction/comparison/`, {
        withCredentials: true
      })
        .then(response => {
          if (response.data.status === 'success') {
            this.models = response.data.models
            this.$nextTick(() => {
              this.initCharts()
            })
          } else {
            this.$message.error(response.data.message)
          }
        })
        .catch(error => {
          console.error('获取模型对比数据失败:', error)
          this.$message.error('获取模型对比数据失败，请重试')
        })
    },
    initCharts() {
      this.initPerformanceChart()
      this.initAucChart()
      this.initTimeChart()
      this.initParamsChart()

      // 响应式调整
      window.addEventListener('resize', () => {
        Object.values(this.charts).forEach(chart => {
          if (chart) chart.resize()
        })
      })
    },
    initAucChart() {
      if (!this.$refs.aucChart) return
      
      const chart = echarts.init(this.$refs.aucChart)
      this.charts.auc = chart
      
      const colors = ['#667eea', '#764ba2', '#f093fb']
      const series = this.models.map((model, index) => {
        return {
          name: `${model.model_type} (AUC: ${(model.performance.auc * 100).toFixed(1)}%)`,
          type: 'line',
          smooth: true,
          data: model.roc_data || [],
          lineStyle: {
            color: colors[index % colors.length],
            width: 2
          },
          itemStyle: {
            color: colors[index % colors.length]
          },
          symbol: 'none'
        }
      })
      
      // 添加对角线（随机猜测线）
      series.push({
        name: '随机猜测',
        type: 'line',
        data: [[0, 0], [1, 1]],
        lineStyle: {
          color: '#999',
          type: 'dashed',
          width: 1
        },
        itemStyle: {
          color: '#999'
        },
        symbol: 'none'
      })
      
      chart.setOption({
        tooltip: {
          trigger: 'axis',
          formatter: function(params) {
            let result = `假阳性率: ${(params[0].data[0] * 100).toFixed(1)}%<br/>`
            params.forEach(param => {
              if (param.seriesName !== '随机猜测') {
                result += `${param.seriesName.split(' (')[0]}: ${(param.data[1] * 100).toFixed(1)}%<br/>`
              }
            })
            return result
          }
        },
        legend: {
          data: [...this.models.map(m => `${m.model_type} (AUC: ${(m.performance.auc * 100).toFixed(1)}%)`), '随机猜测'],
          bottom: 0
        },
        grid: {
          left: '3%',
          right: '4%',
          bottom: '15%',
          containLabel: true
        },
        xAxis: {
          type: 'value',
          name: '假阳性率 (FPR)',
          nameLocation: 'middle',
          nameGap: 25,
          min: 0,
          max: 1,
          axisLabel: {
            formatter: '{value}'
          }
        },
        yAxis: {
          type: 'value',
          name: '真阳性率 (TPR)',
          nameLocation: 'middle',
          nameGap: 35,
          min: 0,
          max: 1,
          axisLabel: {
            formatter: '{value}'
          }
        },
        series: series
      })
    },
    initPerformanceChart() {
      if (!this.$refs.performanceChart) return
      
      const chart = echarts.init(this.$refs.performanceChart)
      this.charts.performance = chart
      
      const modelTypes = this.models.map(model => model.model_type)
      const metrics = ['accuracy', 'precision', 'recall', 'f1_score', 'auc']
      const metricNames = ['准确率', '精确率', '召回率', 'F1分数', 'AUC']
      
      const series = metrics.map((metric, index) => {
        return {
          name: metricNames[index],
          type: 'bar',
          data: this.models.map(model => model.performance[metric] * 100),
          itemStyle: {
            color: ['#667eea', '#764ba2', '#f093fb', '#4facfe', '#43e97b'][index % 5]
          }
        }
      })
      
      chart.setOption({
        tooltip: {
          trigger: 'axis',
          axisPointer: { type: 'shadow' }
        },
        legend: {
          data: metricNames,
          bottom: 0
        },
        grid: {
          left: '3%',
          right: '4%',
          bottom: '15%',
          containLabel: true
        },
        xAxis: {
          type: 'category',
          data: modelTypes
        },
        yAxis: {
          type: 'value',
          axisLabel: {
            formatter: '{value}%'
          }
        },
        series: series
      })
    },
    initTimeChart() {
      if (!this.$refs.timeChart) return
      
      const chart = echarts.init(this.$refs.timeChart)
      this.charts.time = chart
      
      const modelTypes = this.models.map(model => model.model_type)
      
      chart.setOption({
        tooltip: {
          trigger: 'axis',
          axisPointer: { type: 'shadow' }
        },
        legend: {
          data: ['训练时间', '推理时间'],
          bottom: 0
        },
        grid: {
          left: '3%',
          right: '4%',
          bottom: '15%',
          containLabel: true
        },
        xAxis: {
          type: 'category',
          data: modelTypes
        },
        yAxis: {
          type: 'value',
          axisLabel: {
            formatter: '{value}秒'
          }
        },
        series: [
          {
            name: '训练时间',
            type: 'bar',
            data: this.models.map(model => model.training_time),
            itemStyle: { color: '#667eea' }
          },
          {
            name: '推理时间',
            type: 'bar',
            data: this.models.map(model => model.inference_time),
            itemStyle: { color: '#f093fb' }
          }
        ]
      })
    },
    initParamsChart() {
      if (!this.$refs.paramsChart) return
      
      const chart = echarts.init(this.$refs.paramsChart)
      this.charts.params = chart
      
      // 为每个模型单独显示其关键参数，使用分组柱状图
      const seriesData = []
      const colors = ['#4facfe', '#43e97b', '#f093fb', '#f5576c', '#fa709a']
      
      // 定义每个模型的关键参数映射
      const modelParamMapping = {
        '随机森林': ['numTrees', 'maxDepth', 'maxBins'],
        '逻辑回归': ['maxIter', 'regParam', 'elasticNetParam'],
        'XGBoost': ['n_estimators', 'max_depth', 'learning_rate']
      }
      
      // 收集所有参数名称
      const allParamNames = new Set()
      this.models.forEach(model => {
        const modelType = model.model_type
        const keyParams = modelParamMapping[modelType] || []
        keyParams.forEach(param => allParamNames.add(param))
      })
      const paramList = Array.from(allParamNames)
      
      // 为每个参数创建一个系列，每个系列包含所有模型的数据
      paramList.forEach((paramName, paramIndex) => {
        const data = this.models.map(model => {
          const modelType = model.model_type
          const params = model.params || {}
          let value = params[paramName]
          
          // 对特定参数进行处理以提高可读性
          if (paramName === 'regParam' || paramName === 'elasticNetParam' || paramName === 'learning_rate') {
            value = value !== undefined ? value * 100 : null // 放大以便于显示
          }
          
          return value !== undefined && value !== null ? value : '-'
        })
        
        seriesData.push({
          name: paramName,
          type: 'bar',
          data: data,
          itemStyle: { color: colors[paramIndex % colors.length] }
        })
      })
      
      chart.setOption({
        tooltip: {
          trigger: 'axis',
          axisPointer: { type: 'shadow' }
        },
        legend: {
          data: paramList,
          bottom: 0,
          textStyle: { fontSize: 10 }
        },
        grid: {
          left: '3%',
          right: '4%',
          bottom: '15%',
          containLabel: true
        },
        xAxis: {
          type: 'category',
          data: this.models.map(model => model.model_type)
        },
        yAxis: {
          type: 'value',
          name: '参数值'
        },
        series: seriesData.length > 0 ? seriesData : [{
          name: '无参数',
          type: 'bar',
          data: this.models.map(() => 0),
          itemStyle: { color: '#999' }
        }]
      })
    }
  }
}
</script>

<style scoped>
.model-comparison-container {
  height: 100vh;
  display: flex;
  flex-direction: column;
}

.el-header {
  background-color: #fff;
  box-shadow: 0 2px 4px rgba(0, 0, 0, 0.1);
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 0 20px;
  height: 60px;
}

.header-left h1 {
  font-size: 20px;
  margin: 0;
  color: #667eea;
}

.user-info {
  display: flex;
  align-items: center;
  cursor: pointer;
}

.el-container {
  flex: 1;
  overflow: hidden;
}

.sidebar-menu {
  height: 100%;
  border-right: none;
}

.model-comparison-content {
  padding: 20px;
  overflow-y: auto;
}

.page-title-card {
  margin-bottom: 20px;
}

.page-description {
  color: #606266;
  margin: 10px 0 0 0;
}

.chart-card {
  height: 350px;
}

.table-card {
  margin-top: 20px;
}

.chart-container {
  width: 100%;
  height: 280px;
}

.param-item {
  display: flex;
  justify-content: space-between;
  margin-bottom: 8px;
}

.param-key {
  font-weight: bold;
  margin-right: 10px;
}

.param-value {
  color: #667eea;
}
</style>