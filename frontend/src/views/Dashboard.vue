<template>
  <div v-if="loading" class="skeleton-wrapper">
    <Skeleton />
  </div>
  <div v-else class="dashboard-container">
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
          <el-menu-item index="dashboard">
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
        <div class="dashboard-content">
          <!-- 刷新按钮 -->
          <div style="margin-bottom: 20px; text-align: right;">
            <el-button type="primary" @click="refreshDashboardData" :loading="refreshing" size="small">
              <el-icon><Refresh /></el-icon>
              刷新数据
            </el-button>
          </div>
          
          <!-- 关键指标卡片 -->
          <el-row :gutter="20">
            <el-col :span="6">
              <el-card class="stats-card" :class="{ 'fade-in': !loading }">
                <template #header>
                  <div class="card-header">
                    <el-icon><UserFilled /></el-icon>
                    <span>总客户数</span>
                  </div>
                </template>
                <div class="stats-value">{{ dashboardData ? dashboardData.overview.total_customers.toLocaleString() : '--' }}</div>
                <div class="stats-change">+2.5% 较上月</div>
              </el-card>
            </el-col>
            <el-col :span="6">
              <el-card class="stats-card" :class="{ 'fade-in': !loading }">
                <template #header>
                  <div class="card-header">
                    <el-icon><Warning /></el-icon>
                    <span>当前流失率</span>
                  </div>
                </template>
                <div class="stats-value danger">{{ dashboardData ? (dashboardData.overview.churn_rate * 100).toFixed(1) + '%' : '--' }}</div>
                <div class="stats-change danger">+1.2% 较上月</div>
              </el-card>
            </el-col>
            <el-col :span="6">
              <el-card class="stats-card" :class="{ 'fade-in': !loading }">
                <template #header>
                  <div class="card-header">
                    <el-icon><Success /></el-icon>
                    <span>模型准确率</span>
                  </div>
                </template>
                <div class="stats-value success">{{ dashboardData ? (dashboardData.overview.model_accuracy * 100).toFixed(1) + '%' : '--' }}</div>
                <div class="stats-change success">+3.1% 较上季度</div>
              </el-card>
            </el-col>
            <el-col :span="6">
              <el-card class="stats-card" :class="{ 'fade-in': !loading }">
                <template #header>
                  <div class="card-header">
                    <el-icon><TrendCharts /></el-icon>
                    <span>干预后流失率</span>
                  </div>
                </template>
                <div class="stats-value success">{{ dashboardData ? (dashboardData.overview.intervention_churn_rate * 100).toFixed(1) + '%' : '--' }}</div>
                <div class="stats-change success">-8.3% 预期改善</div>
              </el-card>
            </el-col>
          </el-row>

          <!-- 第一行：客户流失情况与模型预测能力 -->
          <el-row :gutter="20" style="margin-top: 20px;">
            <el-col :span="12">
              <el-card class="chart-card" :class="{ 'fade-in': !loading }">
                <template #header>
                  <div class="card-header">
                    <el-icon><PieChart /></el-icon>
                    <span>客户流失分布情况</span>
                  </div>
                </template>
                <div ref="churnDistributionChart" class="chart-container"></div>
              </el-card>
            </el-col>
            <el-col :span="12">
              <el-card class="chart-card" :class="{ 'fade-in': !loading }">
                <template #header>
                  <div class="card-header">
                    <el-icon><Histogram /></el-icon>
                    <span>模型预测能力评估</span>
                  </div>
                </template>
                <div ref="modelPerformanceChart" class="chart-container"></div>
              </el-card>
            </el-col>
          </el-row>

          <!-- 第二行：干预效果对比 -->
          <el-row :gutter="20" style="margin-top: 20px;">
            <el-col :span="12">
              <el-card class="chart-card" :class="{ 'fade-in': !loading }">
                <template #header>
                  <div class="card-header">
                    <el-icon><DataLine /></el-icon>
                    <span>干预前后流失率对比</span>
                  </div>
                </template>
                <div ref="interventionComparisonChart" class="chart-container"></div>
              </el-card>
            </el-col>
            <el-col :span="12">
              <el-card class="chart-card" :class="{ 'fade-in': !loading }">
                <template #header>
                  <div class="card-header">
                    <el-icon><TrendCharts /></el-icon>
                    <span>干预效果趋势分析</span>
                  </div>
                </template>
                <div ref="interventionTrendChart" class="chart-container"></div>
              </el-card>
            </el-col>
          </el-row>

          <!-- 第三行：流失因素分析 -->
          <el-row :gutter="20" style="margin-top: 20px;">
            <el-col :span="12">
              <el-card class="chart-card" :class="{ 'fade-in': !loading }">
                <template #header>
                  <div class="card-header">
                    <el-icon><Rank /></el-icon>
                    <span>流失因素重要性排名</span>
                  </div>
                </template>
                <div ref="factorImportanceChart" class="chart-container"></div>
              </el-card>
            </el-col>
            <el-col :span="12">
              <el-card class="chart-card" :class="{ 'fade-in': !loading }">
                <template #header>
                  <div class="card-header">
                    <el-icon><Connection /></el-icon>
                    <span>流失因素与流失关系热力图</span>
                  </div>
                </template>
                <div ref="factorCorrelationChart" class="chart-container"></div>
              </el-card>
            </el-col>
          </el-row>

          <!-- 第四行：细分分析 -->
          <el-row :gutter="20" style="margin-top: 20px;">
            <el-col :span="24">
              <el-card class="chart-card large" :class="{ 'fade-in': !loading }">
                <template #header>
                  <div class="card-header">
                    <el-icon><DataAnalysis /></el-icon>
                    <span>多维度流失因素分析</span>
                  </div>
                </template>
                <div ref="multiDimensionChart" class="chart-container large"></div>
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
import Skeleton from '../components/Skeleton.vue'

export default {
  name: 'Dashboard',
  components: {
    Skeleton
  },
  data() {
    return {
      activeMenu: 'dashboard',
      user: {
        username: '',
        role: ''
      },
      charts: {},
      dashboardData: null,
      loading: true,
      refreshing: false
    }
  },
  mounted() {
    this.loadUserInfo()
    this.fetchDashboardData()
  },
  methods: {
    loadUserInfo() {
      const userStr = localStorage.getItem('user')
      if (userStr) {
        try {
          const userData = JSON.parse(userStr)
          // 使用Vue的响应式方法更新整个user对象
          this.user = {
            username: userData.username || '未知用户',
            role: userData.role || 'user'
          }
          console.log('用户信息已加载:', this.user)
        } catch (error) {
          console.error('解析用户信息失败:', error)
        }
      }
    },
    fetchDashboardData() {
      // 检查本地缓存
      const cachedData = localStorage.getItem('dashboardData')
      const cachedTime = localStorage.getItem('dashboardDataTime')
      const now = new Date().getTime()
      
      // 如果缓存存在且未过期（5分钟内），使用缓存数据
      if (cachedData && cachedTime && (now - parseInt(cachedTime)) < 5 * 60 * 1000) {
        console.log('使用缓存的Dashboard数据')
        this.dashboardData = JSON.parse(cachedData)
        this.loading = false
        this.$nextTick(() => {
          this.initCharts()
        })
        return
      }
      
      // 从后端API获取Dashboard数据，设置30秒超时
      const apiBaseUrl = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000/api'
      axios.get(`${apiBaseUrl}/data/dashboard/`, {
        withCredentials: true, // 携带cookie，使用session认证
        timeout: 30000 // 30秒超时
      })
        .then(response => {
          if (response.data.status === 'success') {
            this.dashboardData = response.data.data
            this.loading = false
            this.refreshing = false
            
            // 缓存数据到本地
            localStorage.setItem('dashboardData', JSON.stringify(this.dashboardData))
            localStorage.setItem('dashboardDataTime', now.toString())
            
            this.$nextTick(() => {
              this.initCharts()
            })
          } else {
            console.error('获取Dashboard数据失败:', response.data.message)
            this.$message.error('获取数据失败: ' + response.data.message)
            this.loading = false
            this.refreshing = false
          }
        })
        .catch(error => {
          console.error('获取Dashboard数据失败:', error)
          this.loading = false
          this.refreshing = false
          
          // 如果有缓存数据，使用缓存数据作为后备
          if (cachedData) {
            console.log('使用缓存数据作为后备')
            this.dashboardData = JSON.parse(cachedData)
            this.$message.warning('使用缓存数据，可能不是最新的')
            this.$nextTick(() => {
              this.initCharts()
            })
          } else {
            this.$message.error('获取数据失败，请检查网络连接')
          }
        })
    },
    
    // 刷新数据方法
    refreshDashboardData() {
      // 清除本地缓存
      localStorage.removeItem('dashboardData')
      localStorage.removeItem('dashboardDataTime')
      this.refreshing = true
      
      // 清除后端缓存
      const apiBaseUrl = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000/api'
      axios.post(`${apiBaseUrl}/data/dashboard/clear-cache/`, {}, {
        withCredentials: true
      })
        .then(() => {
          console.log('后端缓存已清除')
          // 重新获取数据
          this.fetchDashboardData()
        })
        .catch(error => {
          console.error('清除后端缓存失败:', error)
          // 即使清除缓存失败，也尝试重新获取数据
          this.fetchDashboardData()
        })
    },
    
    handleLogout() {
      localStorage.removeItem('token')
      localStorage.removeItem('user')
      this.$router.push('/login')
    },
    initCharts() {
      this.initChurnDistributionChart()
      this.initModelPerformanceChart()
      this.initInterventionComparisonChart()
      this.initInterventionTrendChart()
      this.initFactorImportanceChart()
      this.initFactorCorrelationChart()
      this.initMultiDimensionChart()

      // 响应式调整
      window.addEventListener('resize', () => {
        Object.values(this.charts).forEach(chart => {
          if (chart) chart.resize()
        })
      })
    },
    
    // 1. 客户流失分布情况 - 饼图
    initChurnDistributionChart() {
      if (!this.dashboardData) return
      
      const chart = echarts.init(this.$refs.churnDistributionChart)
      this.charts.churnDistribution = chart
      
      const data = this.dashboardData.churn_distribution
      
      chart.setOption({
        tooltip: {
          trigger: 'item',
          formatter: '{b}: {c} ({d}%)'
        },
        legend: {
          orient: 'vertical',
          left: 'left',
          top: 'center'
        },
        series: [
          {
            type: 'pie',
            radius: ['40%', '70%'],
            center: ['60%', '50%'],
            avoidLabelOverlap: false,
            itemStyle: {
              borderRadius: 10,
              borderColor: '#fff',
              borderWidth: 2
            },
            label: {
              show: true,
              formatter: '{b}\n{c}人 ({d}%)'
            },
            emphasis: {
              label: {
                show: true,
                fontSize: 16,
                fontWeight: 'bold'
              }
            },
            data: [
              { value: data.churn, name: '已流失', itemStyle: { color: '#f56c6c' } },
              { value: data.non_churn, name: '未流失', itemStyle: { color: '#67c23a' } }
            ]
          }
        ]
      })
    },

    // 2. 模型预测能力评估 - 雷达图
    initModelPerformanceChart() {
      if (!this.dashboardData) return
      
      const chart = echarts.init(this.$refs.modelPerformanceChart)
      this.charts.modelPerformance = chart
      
      const data = this.dashboardData.model_performance
      const models = data.models
      const metrics = data.metrics
      
      chart.setOption({
        tooltip: {
          trigger: 'item'
        },
        legend: {
          data: models,
          bottom: 0
        },
        radar: {
          indicator: metrics.map(metric => ({ name: metric.name, max: 100 })),
          radius: '65%',
          center: ['50%', '45%']
        },
        series: [{
          type: 'radar',
          data: models.map((model, index) => {
            const color = ['#667eea', '#f56c6c', '#67c23a'][index % 3]
            const values = metrics.map(metric => metric.values[index])
            return {
              value: values,
              name: model,
              itemStyle: { color },
              areaStyle: { opacity: 0.3 }
            }
          })
        }]
      })
    },

    // 3. 干预前后流失率对比 - 柱状图
    initInterventionComparisonChart() {
      if (!this.dashboardData) return
      
      const chart = echarts.init(this.$refs.interventionComparisonChart)
      this.charts.interventionComparison = chart
      
      const data = this.dashboardData.intervention_comparison
      
      chart.setOption({
        tooltip: {
          trigger: 'axis',
          axisPointer: { type: 'shadow' }
        },
        legend: {
          data: ['干预前', '干预后'],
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
          data: data.categories
        },
        yAxis: {
          type: 'value',
          axisLabel: {
            formatter: '{value}%'
          }
        },
        series: [
          {
            name: '干预前',
            type: 'bar',
            data: data.before.map(value => value * 100),
            itemStyle: { color: '#f56c6c' }
          },
          {
            name: '干预后',
            type: 'bar',
            data: data.after.map(value => value * 100),
            itemStyle: { color: '#67c23a' }
          }
        ]
      })
    },

    // 4. 干预效果趋势分析 - 折线图
    initInterventionTrendChart() {
      if (!this.dashboardData) return
      
      const chart = echarts.init(this.$refs.interventionTrendChart)
      this.charts.interventionTrend = chart
      
      const data = this.dashboardData.intervention_trend
      
      chart.setOption({
        tooltip: {
          trigger: 'axis'
        },
        legend: {
          data: ['实际流失率', '预测流失率', '干预后预测'],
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
          boundaryGap: false,
          data: data.map(item => item.month)
        },
        yAxis: {
          type: 'value',
          axisLabel: {
            formatter: '{value}%'
          }
        },
        series: [
          {
            name: '实际流失率',
            type: 'line',
            data: data.map(item => item.actual ? item.actual * 100 : null),
            itemStyle: { color: '#909399' },
            lineStyle: { type: 'solid' }
          },
          {
            name: '预测流失率',
            type: 'line',
            data: data.map(item => item.predicted ? item.predicted * 100 : null),
            itemStyle: { color: '#f56c6c' },
            lineStyle: { type: 'dashed' }
          },
          {
            name: '干预后预测',
            type: 'line',
            data: data.map(item => item.after_intervention ? item.after_intervention * 100 : null),
            itemStyle: { color: '#67c23a' },
            lineStyle: { type: 'solid', width: 3 },
            areaStyle: {
              color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
                { offset: 0, color: 'rgba(103, 194, 58, 0.3)' },
                { offset: 1, color: 'rgba(103, 194, 58, 0.05)' }
              ])
            }
          }
        ]
      })
    },

    // 5. 流失因素重要性排名 - 横向柱状图
    initFactorImportanceChart() {
      if (!this.dashboardData) return
      
      const chart = echarts.init(this.$refs.factorImportanceChart)
      this.charts.factorImportance = chart
      
      const data = this.dashboardData.factor_importance
      
      // 确保数据按重要性降序排序
      const sortedData = [...data].sort((a, b) => b.importance - a.importance)
      
      chart.setOption({
        tooltip: {
          trigger: 'axis',
          axisPointer: { type: 'shadow' },
          formatter: function(params) {
            return `${params.name}<br/>重要性: ${params.value}%`
          }
        },
        grid: {
          left: '3%',
          right: '15%',
          bottom: '5%',
          top: '3%',
          containLabel: true
        },
        xAxis: {
          type: 'value',
          axisLabel: {
            formatter: '{value}%'
          },
          min: 0, // 确保X轴从0开始
          max: 30  // 设置适当的最大值
        },
        yAxis: {
          type: 'category',
          data: sortedData.map(item => item.factor),
          inverse: true,
          axisLabel: {
            fontSize: 12,
            interval: 0
          }
        },
        series: [
          {
            type: 'bar',
            data: sortedData.map(item => ({
              value: item.importance,
              itemStyle: { color: item.color }
            })),
            label: {
              show: true,
              position: 'right',
              formatter: '{c}%',
              fontSize: 11
            },
            barWidth: '60%'
          }
        ]
      })
    },

    // 6. 流失因素与流失关系热力图
    initFactorCorrelationChart() {
      if (!this.dashboardData) return
      
      const chart = echarts.init(this.$refs.factorCorrelationChart)
      this.charts.factorCorrelation = chart
      
      const data = this.dashboardData.factor_correlation
      const factors = data.factors
      
      chart.setOption({
        tooltip: {
          position: 'top',
          formatter: function(params) {
            return `${factors[params.data[0]]} vs ${factors[params.data[1]]}<br/>相关系数: ${params.data[2]}`
          }
        },
        grid: {
          height: '75%',
          top: '5%',
          left: '15%',
          right: '5%'
        },
        xAxis: {
          type: 'category',
          data: factors,
          splitArea: { show: true },
          axisLabel: { 
            rotate: 45,
            fontSize: 10,
            interval: 0
          }
        },
        yAxis: {
          type: 'category',
          data: factors,
          splitArea: { show: true },
          axisLabel: {
            fontSize: 10,
            interval: 0
          }
        },
        visualMap: {
          min: 0,
          max: 1,
          calculable: true,
          orient: 'horizontal',
          left: 'center',
          bottom: '0%',
          inRange: {
            color: ['#e0f3f8', '#abd9e9', '#74add1', '#4575b4', '#313695']
          }
        },
        series: [{
          type: 'heatmap',
          data: data.data,
          label: {
            show: true,
            fontSize: 8,
            formatter: function(params) {
              return params.data[2].toFixed(2)
            }
          },
          emphasis: {
            itemStyle: {
              shadowBlur: 10,
              shadowColor: 'rgba(0, 0, 0, 0.5)'
            }
          }
        }]
      })
    },

    // 7. 多维度流失因素分析 - 桑基图
    initMultiDimensionChart() {
      if (!this.dashboardData) return
      
      const chart = echarts.init(this.$refs.multiDimensionChart)
      this.charts.multiDimension = chart
      
      const data = this.dashboardData.sankey_data
      
      chart.setOption({
        tooltip: {
          trigger: 'item',
          triggerOn: 'mousemove'
        },
        series: {
          type: 'sankey',
          layout: 'none',
          emphasis: {
            focus: 'adjacency'
          },
          data: data.nodes,
          links: data.links,
          lineStyle: {
            color: 'gradient',
            curveness: 0.5
          },
          itemStyle: {
            color: '#667eea',
            borderWidth: 1,
            borderColor: '#aaa'
          },
          label: {
            color: 'rgba(0,0,0,0.7)',
            fontSize: 10,
            formatter: function(params) {
              // 简化标签显示，避免重叠
              return params.name.length > 6 ? params.name.substring(0, 6) + '...' : params.name
            }
          },
          nodeWidth: 20,
          nodeGap: 8,
          layoutIterations: 32
        }
      })
    }
  }
}
</script>

<style scoped>
.dashboard-container {
  height: 100vh;
  display: flex;
  flex-direction: column;
}

.skeleton-wrapper {
  height: 100vh;
  overflow: hidden;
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

.dashboard-content {
  padding: 20px;
  overflow-y: auto;
}

.stats-card {
  height: 150px;
  transition: all 0.5s ease;
}

.chart-card {
  height: 600px;
  transition: all 0.5s ease;
}

.chart-card.large {
  height: 700px;
}

.fade-in {
  animation: fadeIn 0.5s ease-in-out;
}

.card-header {
  display: flex;
  align-items: center;
  gap: 8px;
}

.stats-value {
  font-size: 28px;
  font-weight: bold;
  margin: 10px 0;
}

.stats-change {
  font-size: 14px;
}

.danger {
  color: #f56c6c;
}

.success {
  color: #67c23a;
}

.chart-container {
  width: 100%;
  height: 530px;
}

.chart-container.large {
  height: 630px;
}

@keyframes fadeIn {
  from {
    opacity: 0;
    transform: translateY(10px);
  }
  to {
    opacity: 1;
    transform: translateY(0);
  }
}
</style>