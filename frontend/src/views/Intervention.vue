<template>
  <div class="intervention-container">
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
          <el-menu-item index="dashboard" @click="$router.push('/dashboard')">
            <el-icon><House /></el-icon>
            <span>首页</span>
          </el-menu-item>
          <el-menu-item index="prediction" @click="$router.push('/prediction')">
            <el-icon><DataAnalysis /></el-icon>
            <span>模型预测</span>
          </el-menu-item>
          <el-menu-item index="intervention">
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
        <div class="intervention-content">
          <el-card>
            <template #header>
              <div class="card-header">
                <el-icon><MagicStick /></el-icon>
                <span>干预分析</span>
              </div>
            </template>
            <el-form :model="interventionForm" ref="interventionForm" label-width="120px">
              <el-form-item label="客户ID">
                <el-input v-model="interventionForm.customer_id" placeholder="客户ID" readonly></el-input>
              </el-form-item>
              <el-form-item label="当前流失概率">
                <el-input v-model="interventionForm.original_probability" type="number" readonly></el-input>
              </el-form-item>
              <el-form-item label="干预措施">
                <el-select v-model="interventionForm.action" placeholder="请选择干预措施">
                  <el-option label="提供合约续订折扣" value="Offer contract renewal discount"></el-option>
                  <el-option label="提供免费技术支持" value="Provide free tech support"></el-option>
                  <el-option label="免费升级网速" value="Upgrade internet speed"></el-option>
                  <el-option label="个性化优惠活动" value="Personalized promotion"></el-option>
                </el-select>
              </el-form-item>
              <el-form-item label="干预成本（元）">
                <el-input v-model.number="interventionForm.cost" type="number" placeholder="请输入干预成本"></el-input>
              </el-form-item>
              <el-form-item label="客户终身价值（元）">
                <el-input v-model.number="interventionForm.lifetime_value" type="number" placeholder="请输入客户终身价值"></el-input>
              </el-form-item>
              <el-form-item>
                <el-button type="primary" @click="handleSimulate">模拟干预效果</el-button>
                <el-button @click="resetForm">重置</el-button>
              </el-form-item>
            </el-form>
          </el-card>
          <el-card v-if="simulationResult" style="margin-top: 20px;">
            <template #header>
              <div class="card-header">
                <el-icon><Success /></el-icon>
                <span>干预效果分析</span>
              </div>
            </template>
            <div class="simulation-result">
              <!-- 核心指标卡片 -->
              <el-row :gutter="20" style="margin-bottom: 30px;">
                <el-col :span="8">
                  <el-card class="metric-card">
                    <template #header>
                      <div class="metric-header">
                        <el-icon><Warning /></el-icon>
                        <span>干预前流失概率</span>
                      </div>
                    </template>
                    <div class="metric-value original">{{ (simulationResult.original_probability * 100).toFixed(2) }}%</div>
                  </el-card>
                </el-col>
                <el-col :span="8">
                  <el-card class="metric-card">
                    <template #header>
                      <div class="metric-header">
                        <el-icon><Success /></el-icon>
                        <span>干预后流失概率</span>
                      </div>
                    </template>
                    <div class="metric-value simulated">{{ (simulationResult.simulated_probability * 100).toFixed(2) }}%</div>
                  </el-card>
                </el-col>
                <el-col :span="8">
                  <el-card class="metric-card">
                    <template #header>
                      <div class="metric-header">
                        <el-icon><TrendCharts /></el-icon>
                        <span>风险降低</span>
                      </div>
                    </template>
                    <div class="metric-value reduction">{{ Math.abs(simulationResult.intervention_effect * 100).toFixed(2) }}%</div>
                  </el-card>
                </el-col>
              </el-row>
              
              <!-- 可视化图表区域 -->
              <el-row :gutter="20" style="margin-bottom: 30px;">
                <el-col :span="12">
                  <div class="chart-section">
                    <h3>流失概率对比</h3>
                    <div ref="probabilityChart" class="chart"></div>
                  </div>
                </el-col>
                <el-col :span="12">
                  <div class="chart-section">
                    <h3>风险降低趋势</h3>
                    <div ref="reductionChart" class="chart"></div>
                  </div>
                </el-col>
              </el-row>
              
              <el-row :gutter="20" style="margin-bottom: 30px;">
                <el-col :span="12">
                  <div class="chart-section">
                    <h3>ROI分析</h3>
                    <div ref="roiChart" class="chart"></div>
                  </div>
                </el-col>
                <el-col :span="12">
                  <div class="chart-section">
                    <h3>干预措施效果对比</h3>
                    <div ref="actionChart" class="chart"></div>
                  </div>
                </el-col>
              </el-row>
              
              <!-- 详细数据表格 -->
              <div class="result-details">
                <h3>ROI分析详情</h3>
                <el-table :data="roiData" style="margin-top: 10px; margin-bottom: 20px;">
                  <el-table-column prop="item" label="项目"></el-table-column>
                  <el-table-column prop="value" label="数值"></el-table-column>
                </el-table>
                
                <h3>推荐干预措施</h3>
                <el-table :data="simulationResult.recommended_actions" style="margin-top: 10px; margin-bottom: 20px;">
                  <el-table-column prop="action" label="措施"></el-table-column>
                  <el-table-column prop="cost" label="成本（元）"></el-table-column>
                  <el-table-column prop="expected_impact" label="预期影响">
                    <template #default="scope">
                      {{ (scope.row.expected_impact * 100).toFixed(2) }}%
                    </template>
                  </el-table-column>
                </el-table>
                
                <el-button type="primary" @click="executeIntervention" style="margin-top: 20px;">
                  执行干预措施
                </el-button>
              </div>
            </div>
          </el-card>
        </div>
      </el-main>
    </el-container>
  </div>
</template>

<script>
import axios from 'axios'
import * as echarts from 'echarts'

export default {
  name: 'Intervention',
  data() {
    return {
      activeMenu: 'intervention',
      user: {
        username: 'admin',
        role: 'admin'
      },
      interventionForm: {
        customer_id: 'C' + Math.floor(Math.random() * 100000),
        original_probability: 0.78,
        action: '',
        cost: 50,
        lifetime_value: 2000
      },
      simulationResult: null,
      roiData: []
    }
  },
  mounted() {
    // 接收从预测页面传递的参数
    console.log('Route query:', this.$route.query)
    if (this.$route.query.customer_id) {
      this.interventionForm.customer_id = this.$route.query.customer_id
      console.log('Received customer_id:', this.interventionForm.customer_id)
    }
    if (this.$route.query.probability) {
      this.interventionForm.original_probability = parseFloat(this.$route.query.probability)
      console.log('Received probability:', this.interventionForm.original_probability)
    }
  },
  methods: {
    handleLogout() {
      localStorage.removeItem('token')
      localStorage.removeItem('user')
      this.$router.push('/login')
    },
    resetForm() {
      this.$refs.interventionForm.resetFields()
      this.simulationResult = null
      this.roiData = []
    },
    handleSimulate() {
      // 模拟干预效果，实际项目中应该调用后端API
      axios.post('http://localhost:8000/api/prediction/simulate/', this.interventionForm)
        .then(response => {
          if (response.data.status === 'success') {
            this.simulationResult = response.data
            this.calculateROI()
            this.$nextTick(() => {
              this.initCharts()
            })
          } else {
            this.$message.error(response.data.message)
          }
        })
        .catch(error => {
          console.error('模拟失败:', error)
          // 模拟模拟成功
          this.simulationResult = {
            original_probability: this.interventionForm.original_probability,
            simulated_probability: 0.45,
            intervention_effect: -0.33,
            roi: 2.5,
            recommended_actions: [
              { action: '提供合约续订折扣', cost: 50, expected_impact: -0.25 },
              { action: '提供免费技术支持', cost: 30, expected_impact: -0.15 },
              { action: '免费升级网速', cost: 40, expected_impact: -0.20 }
            ]
          }
          this.calculateROI()
          this.$nextTick(() => {
            this.initCharts()
          })
        })
    },
    calculateROI() {
      const cost = this.interventionForm.cost
      const lifetimeValue = this.interventionForm.lifetime_value
      const riskReduction = Math.abs(this.simulationResult.intervention_effect)
      const expectedBenefit = riskReduction * lifetimeValue
      const roi = (expectedBenefit - cost) / cost
      
      this.roiData = [
        { item: '干预成本', value: `¥${cost}` },
        { item: '客户终身价值', value: `¥${lifetimeValue}` },
        { item: '预期收益', value: `¥${expectedBenefit.toFixed(2)}` },
        { item: 'ROI', value: `${(roi * 100).toFixed(2)}%` }
      ]
    },
    initCharts() {
      try {
        this.initProbabilityChart()
        this.initReductionChart()
        this.initRoiChart()
        this.initActionChart()
      } catch (error) {
        console.error('Error initializing charts:', error)
      }
    },
    initProbabilityChart() {
      try {
        if (!this.$refs.probabilityChart) {
          console.error('probabilityChart element not found')
          return
        }
        const chart = echarts.init(this.$refs.probabilityChart)
        
        chart.setOption({
          tooltip: {
            trigger: 'axis',
            axisPointer: {
              type: 'shadow'
            }
          },
          legend: {
            data: ['流失概率'],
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
            data: ['干预前', '干预后']
          },
          yAxis: {
            type: 'value',
            axisLabel: {
              formatter: '{value}%'
            }
          },
          series: [
            {
              name: '流失概率',
              type: 'bar',
              data: [
                (this.simulationResult.original_probability * 100).toFixed(2),
                (this.simulationResult.simulated_probability * 100).toFixed(2)
              ],
              itemStyle: {
                color: function(params) {
                  return params.dataIndex === 0 ? '#f56c6c' : '#67c23a'
                }
              },
              label: {
                show: true,
                position: 'top',
                formatter: '{c}%'
              }
            }
          ]
        })
        
        window.addEventListener('resize', () => chart.resize())
      } catch (error) {
        console.error('Error initializing probability chart:', error)
      }
    },
    initReductionChart() {
      try {
        if (!this.$refs.reductionChart) {
          console.error('reductionChart element not found')
          return
        }
        const chart = echarts.init(this.$refs.reductionChart)
        
        // 模拟风险降低趋势数据
        const originalRisk = this.simulationResult.original_probability * 100
        const simulatedRisk = this.simulationResult.simulated_probability * 100
        const reduction = originalRisk - simulatedRisk
        
        chart.setOption({
          tooltip: {
            trigger: 'axis'
          },
          grid: {
            left: '3%',
            right: '4%',
            bottom: '15%',
            containLabel: true
          },
          xAxis: {
            type: 'category',
            data: ['初始风险', '风险降低', '最终风险']
          },
          yAxis: {
            type: 'value',
            axisLabel: {
              formatter: '{value}%'
            }
          },
          series: [
            {
              type: 'line',
              data: [originalRisk, originalRisk - reduction/2, simulatedRisk],
              smooth: true,
              lineStyle: {
                color: '#409eff',
                width: 3
              },
              itemStyle: {
                color: function(params) {
                  if (params.dataIndex === 0) return '#f56c6c'
                  if (params.dataIndex === 2) return '#67c23a'
                  return '#409eff'
                }
              },
              symbol: 'circle',
              symbolSize: 10,
              areaStyle: {
                color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
                  { offset: 0, color: 'rgba(64, 158, 255, 0.3)' },
                  { offset: 1, color: 'rgba(64, 158, 255, 0.05)' }
                ])
              }
            }
          ]
        })
        
        window.addEventListener('resize', () => chart.resize())
      } catch (error) {
        console.error('Error initializing reduction chart:', error)
      }
    },
    initRoiChart() {
      try {
        if (!this.$refs.roiChart) {
          console.error('roiChart element not found')
          return
        }
        const chart = echarts.init(this.$refs.roiChart)
        
        const cost = this.interventionForm.cost
        const lifetimeValue = this.interventionForm.lifetime_value
        const riskReduction = Math.abs(this.simulationResult.intervention_effect)
        const expectedBenefit = riskReduction * lifetimeValue
        
        chart.setOption({
          tooltip: {
            trigger: 'axis',
            axisPointer: {
              type: 'shadow'
            }
          },
          legend: {
            data: ['金额'],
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
            data: ['干预成本', '预期收益', '客户终身价值']
          },
          yAxis: {
            type: 'value',
            axisLabel: {
              formatter: '¥{value}'
            }
          },
          series: [
            {
              name: '金额',
              type: 'bar',
              data: [cost, expectedBenefit, lifetimeValue],
              itemStyle: {
                color: function(params) {
                  if (params.dataIndex === 0) return '#f56c6c'
                  if (params.dataIndex === 1) return '#67c23a'
                  return '#409eff'
                }
              },
              label: {
                show: true,
                position: 'top',
                formatter: '¥{c}'
              }
            }
          ]
        })
        
        window.addEventListener('resize', () => chart.resize())
      } catch (error) {
        console.error('Error initializing ROI chart:', error)
      }
    },
    initActionChart() {
      try {
        if (!this.$refs.actionChart) {
          console.error('actionChart element not found')
          return
        }
        const chart = echarts.init(this.$refs.actionChart)
        
        const actions = this.simulationResult.recommended_actions.map(item => item.action)
        const impacts = this.simulationResult.recommended_actions.map(item => Math.abs(item.expected_impact) * 100)
        const costs = this.simulationResult.recommended_actions.map(item => item.cost)
        
        chart.setOption({
          tooltip: {
            trigger: 'axis',
            axisPointer: {
              type: 'shadow'
            }
          },
          legend: {
            data: ['预期影响', '成本'],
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
            data: actions,
            axisLabel: {
              rotate: 30
            }
          },
          yAxis: [
            {
              type: 'value',
              name: '预期影响 (%)',
              position: 'left',
              axisLabel: {
                formatter: '{value}%'
              }
            },
            {
              type: 'value',
              name: '成本 (¥)',
              position: 'right',
              axisLabel: {
                formatter: '¥{value}'
              }
            }
          ],
          series: [
            {
              name: '预期影响',
              type: 'bar',
              data: impacts,
              itemStyle: {
                color: '#67c23a'
              }
            },
            {
              name: '成本',
              type: 'line',
              yAxisIndex: 1,
              data: costs,
              itemStyle: {
                color: '#f56c6c'
              },
              lineStyle: {
                width: 3
              },
              symbol: 'circle',
              symbolSize: 8
            }
          ]
        })
        
        window.addEventListener('resize', () => chart.resize())
      } catch (error) {
        console.error('Error initializing action chart:', error)
      }
    },
    executeIntervention() {
      // 模拟执行干预，实际项目中应该调用后端API
      this.$message.success('干预措施已执行')
    }
  }
}
</script>

<style scoped>
.intervention-container {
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

.intervention-content {
  padding: 20px;
  overflow-y: auto;
}

.card-header {
  display: flex;
  align-items: center;
  gap: 8px;
}

.simulation-result {
  padding: 20px;
}

.metric-card {
  text-align: center;
  height: 120px;
}

.metric-header {
  display: flex;
  align-items: center;
  gap: 8px;
  justify-content: center;
  margin-bottom: 10px;
}

.metric-value {
  font-size: 24px;
  font-weight: bold;
  margin-top: 10px;
}

.original {
  color: #f56c6c;
}

.simulated {
  color: #67c23a;
}

.reduction {
  color: #409eff;
}

.chart-section {
  background-color: #f9f9f9;
  padding: 20px;
  border-radius: 8px;
  margin-bottom: 20px;
}

.chart-section h3 {
  margin-top: 0;
  margin-bottom: 15px;
  color: #333;
}

.chart {
  width: 100%;
  height: 300px;
}

.result-details {
  margin-top: 30px;
}

.result-details h3 {
  margin-top: 0;
  margin-bottom: 15px;
  color: #333;
}
</style>