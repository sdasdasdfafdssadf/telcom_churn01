<template>
  <div class="dashboard-container">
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
          <!-- 关键指标卡片 -->
          <el-row :gutter="20">
            <el-col :span="6">
              <el-card class="stats-card">
                <template #header>
                  <div class="card-header">
                    <el-icon><UserFilled /></el-icon>
                    <span>总客户数</span>
                  </div>
                </template>
                <div class="stats-value">7,043</div>
                <div class="stats-change">+2.5% 较上月</div>
              </el-card>
            </el-col>
            <el-col :span="6">
              <el-card class="stats-card">
                <template #header>
                  <div class="card-header">
                    <el-icon><Warning /></el-icon>
                    <span>当前流失率</span>
                  </div>
                </template>
                <div class="stats-value danger">26.5%</div>
                <div class="stats-change danger">+1.2% 较上月</div>
              </el-card>
            </el-col>
            <el-col :span="6">
              <el-card class="stats-card">
                <template #header>
                  <div class="card-header">
                    <el-icon><Success /></el-icon>
                    <span>模型准确率</span>
                  </div>
                </template>
                <div class="stats-value success">85.3%</div>
                <div class="stats-change success">+3.1% 较上季度</div>
              </el-card>
            </el-col>
            <el-col :span="6">
              <el-card class="stats-card">
                <template #header>
                  <div class="card-header">
                    <el-icon><TrendCharts /></el-icon>
                    <span>干预后流失率</span>
                  </div>
                </template>
                <div class="stats-value success">18.2%</div>
                <div class="stats-change success">-8.3% 预期改善</div>
              </el-card>
            </el-col>
          </el-row>

          <!-- 第一行：客户流失情况与模型预测能力 -->
          <el-row :gutter="20" style="margin-top: 20px;">
            <el-col :span="12">
              <el-card class="chart-card">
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
              <el-card class="chart-card">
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
              <el-card class="chart-card">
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
              <el-card class="chart-card">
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
              <el-card class="chart-card">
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
              <el-card class="chart-card">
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
              <el-card class="chart-card large">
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

export default {
  name: 'Dashboard',
  data() {
    return {
      activeMenu: 'dashboard',
      user: {
        username: 'admin',
        role: 'admin'
      },
      charts: {}
    }
  },
  mounted() {
    this.initCharts()
  },
  beforeUnmount() {
    // 清理图表实例
    Object.values(this.charts).forEach(chart => {
      if (chart) chart.dispose()
    })
  },
  methods: {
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
      const chart = echarts.init(this.$refs.churnDistributionChart)
      this.charts.churnDistribution = chart
      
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
              { value: 1866, name: '已流失', itemStyle: { color: '#f56c6c' } },
              { value: 5177, name: '未流失', itemStyle: { color: '#67c23a' } }
            ]
          }
        ]
      })
    },

    // 2. 模型预测能力评估 - 雷达图
    initModelPerformanceChart() {
      const chart = echarts.init(this.$refs.modelPerformanceChart)
      this.charts.modelPerformance = chart
      
      chart.setOption({
        tooltip: {
          trigger: 'item'
        },
        legend: {
          data: ['随机森林', '逻辑回归', 'XGBoost'],
          bottom: 0
        },
        radar: {
          indicator: [
            { name: '准确率', max: 100 },
            { name: '精确率', max: 100 },
            { name: '召回率', max: 100 },
            { name: 'F1分数', max: 100 },
            { name: 'AUC', max: 100 }
          ],
          radius: '65%',
          center: ['50%', '45%']
        },
        series: [{
          type: 'radar',
          data: [
            {
              value: [85.3, 82.1, 78.5, 80.2, 88.6],
              name: '随机森林',
              itemStyle: { color: '#667eea' },
              areaStyle: { opacity: 0.3 }
            },
            {
              value: [79.2, 76.8, 74.3, 75.5, 82.1],
              name: '逻辑回归',
              itemStyle: { color: '#f56c6c' },
              areaStyle: { opacity: 0.3 }
            },
            {
              value: [87.1, 84.5, 81.2, 82.8, 90.3],
              name: 'XGBoost',
              itemStyle: { color: '#67c23a' },
              areaStyle: { opacity: 0.3 }
            }
          ]
        }]
      })
    },

    // 3. 干预前后流失率对比 - 柱状图
    initInterventionComparisonChart() {
      const chart = echarts.init(this.$refs.interventionComparisonChart)
      this.charts.interventionComparison = chart
      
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
          data: ['总体', '高价值客户', '新客户', '长期客户', '合约到期']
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
            data: [26.5, 32.1, 28.3, 18.5, 45.2],
            itemStyle: { color: '#f56c6c' }
          },
          {
            name: '干预后',
            type: 'bar',
            data: [18.2, 22.5, 19.8, 12.3, 28.6],
            itemStyle: { color: '#67c23a' }
          }
        ]
      })
    },

    // 4. 干预效果趋势分析 - 折线图
    initInterventionTrendChart() {
      const chart = echarts.init(this.$refs.interventionTrendChart)
      this.charts.interventionTrend = chart
      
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
          data: ['1月', '2月', '3月', '4月', '5月', '6月', '7月预测', '8月预测']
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
            data: [24.5, 25.2, 26.8, 27.1, 26.9, 26.5, null, null],
            itemStyle: { color: '#909399' },
            lineStyle: { type: 'solid' }
          },
          {
            name: '预测流失率',
            type: 'line',
            data: [24.5, 25.2, 26.8, 27.1, 26.9, 26.5, 27.8, 28.5],
            itemStyle: { color: '#f56c6c' },
            lineStyle: { type: 'dashed' }
          },
          {
            name: '干预后预测',
            type: 'line',
            data: [null, null, null, null, null, 26.5, 22.3, 18.2],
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
      const chart = echarts.init(this.$refs.factorImportanceChart)
      this.charts.factorImportance = chart
      
      chart.setOption({
        tooltip: {
          trigger: 'axis',
          axisPointer: { type: 'shadow' }
        },
        grid: {
          left: '3%',
          right: '4%',
          bottom: '3%',
          containLabel: true
        },
        xAxis: {
          type: 'value',
          axisLabel: {
            formatter: '{value}%'
          }
        },
        yAxis: {
          type: 'category',
          data: ['支付方式', '技术支持', '在线安全', '设备保护', '流媒体TV', 
                 '流媒体电影', '合约类型', '月消费', '在网时长', '总消费'],
          inverse: true
        },
        series: [
          {
            type: 'bar',
            data: [
              { value: 8.5, itemStyle: { color: '#e6a23c' } },
              { value: 9.2, itemStyle: { color: '#e6a23c' } },
              { value: 10.1, itemStyle: { color: '#e6a23c' } },
              { value: 11.3, itemStyle: { color: '#e6a23c' } },
              { value: 12.5, itemStyle: { color: '#67c23a' } },
              { value: 13.2, itemStyle: { color: '#67c23a' } },
              { value: 15.8, itemStyle: { color: '#f56c6c' } },
              { value: 18.5, itemStyle: { color: '#f56c6c' } },
              { value: 22.3, itemStyle: { color: '#f56c6c' } },
              { value: 25.6, itemStyle: { color: '#f56c6c' } }
            ],
            label: {
              show: true,
              position: 'right',
              formatter: '{c}%'
            }
          }
        ]
      })
    },

    // 6. 流失因素与流失关系热力图
    initFactorCorrelationChart() {
      const chart = echarts.init(this.$refs.factorCorrelationChart)
      this.charts.factorCorrelation = chart
      
      const factors = ['合约类型', '月消费', '在网时长', '支付方式', '技术支持']
      const data = [
        [0, 0, 0.85], [0, 1, 0.72], [0, 2, 0.68], [0, 3, 0.45], [0, 4, 0.38],
        [1, 0, 0.72], [1, 1, 0.91], [1, 2, 0.65], [1, 3, 0.52], [1, 4, 0.41],
        [2, 0, 0.68], [2, 1, 0.65], [2, 2, 0.88], [2, 3, 0.48], [2, 4, 0.35],
        [3, 0, 0.45], [3, 1, 0.52], [3, 2, 0.48], [3, 3, 0.76], [3, 4, 0.42],
        [4, 0, 0.38], [4, 1, 0.41], [4, 2, 0.35], [4, 3, 0.42], [4, 4, 0.82]
      ]
      
      chart.setOption({
        tooltip: {
          position: 'top',
          formatter: function(params) {
            return `${factors[params.data[0]]} vs ${factors[params.data[1]]}<br/>相关系数: ${params.data[2]}`
          }
        },
        grid: {
          height: '70%',
          top: '10%'
        },
        xAxis: {
          type: 'category',
          data: factors,
          splitArea: { show: true },
          axisLabel: { rotate: 30 }
        },
        yAxis: {
          type: 'category',
          data: factors,
          splitArea: { show: true }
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
          data: data,
          label: {
            show: true,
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
      const chart = echarts.init(this.$refs.multiDimensionChart)
      this.charts.multiDimension = chart
      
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
          data: [
            { name: '高月消费' },
            { name: '低月消费' },
            { name: '长期合约' },
            { name: '短期合约' },
            { name: '高在网时长' },
            { name: '低在网时长' },
            { name: '使用增值服务' },
            { name: '未使用增值服务' },
            { name: '流失' },
            { name: '留存' }
          ],
          links: [
            { source: '高月消费', target: '流失', value: 320 },
            { source: '高月消费', target: '留存', value: 680 },
            { source: '低月消费', target: '流失', value: 580 },
            { source: '低月消费', target: '留存', value: 420 },
            { source: '长期合约', target: '流失', value: 180 },
            { source: '长期合约', target: '留存', value: 820 },
            { source: '短期合约', target: '流失', value: 720 },
            { source: '短期合约', target: '留存', value: 280 },
            { source: '高在网时长', target: '流失', value: 220 },
            { source: '高在网时长', target: '留存', value: 780 },
            { source: '低在网时长', target: '流失', value: 680 },
            { source: '低在网时长', target: '留存', value: 320 },
            { source: '使用增值服务', target: '流失', value: 280 },
            { source: '使用增值服务', target: '留存', value: 720 },
            { source: '未使用增值服务', target: '流失', value: 620 },
            { source: '未使用增值服务', target: '留存', value: 380 }
          ],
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
            fontSize: 12
          }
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

.chart-card {
  height: 350px;
}

.chart-card.large {
  height: 450px;
}

.chart-container {
  width: 100%;
  height: 280px;
}

.chart-container.large {
  height: 380px;
}
</style>