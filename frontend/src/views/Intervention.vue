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
          <el-menu-item index="model-comparison" @click="$router.push('/model-comparison')">
            <el-icon><DataLine /></el-icon>
            <span>模型对比</span>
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
                <el-select v-model="interventionForm.actions" multiple placeholder="请选择干预措施" style="width: 100%;">
                  <el-option label="提供合约续订折扣" value="提供合约续订折扣"></el-option>
                  <el-option label="提供免费技术支持" value="提供免费技术支持"></el-option>
                  <el-option label="免费升级网速" value="免费升级网速"></el-option>
                  <el-option label="个性化优惠活动" value="个性化优惠活动"></el-option>
                  <el-option label="改进网络质量" value="改进网络质量"></el-option>
                  <el-option label="优化客服体验" value="优化客服体验"></el-option>
                  <el-option label="提高账单准确性" value="提高账单准确性"></el-option>
                  <el-option label="减少投诉处理时间" value="减少投诉处理时间"></el-option>
                  <el-option label="提供家庭套餐优惠" value="提供家庭套餐优惠"></el-option>
                  <el-option label="增加服务使用频率" value="增加服务使用频率"></el-option>
                  <el-option label="优化支付方式" value="优化支付方式"></el-option>
                  <el-option label="针对年轻客户的优惠" value="针对年轻客户的优惠"></el-option>
                  <el-option label="针对农村地区的服务优化" value="针对农村地区的服务优化"></el-option>
                  <el-option label="鼓励升级行为" value="鼓励升级行为"></el-option>
                  <el-option label="提供设备保护服务" value="提供设备保护服务"></el-option>
                  <el-option label="提供在线安全服务" value="提供在线安全服务"></el-option>
                </el-select>
              </el-form-item>
              <el-form-item label="干预成本（元）">
                <el-input v-model.number="interventionForm.cost" type="number" placeholder="请输入干预成本"></el-input>
              </el-form-item>
              <el-form-item label="客户终身价值（元）">
                <el-input v-model.number="interventionForm.lifetime_value" type="number" placeholder="请输入客户终身价值"></el-input>
              </el-form-item>
              <el-form-item label="预算限制（元）">
                <el-input v-model.number="interventionForm.budget" type="number" placeholder="请输入预算限制"></el-input>
              </el-form-item>
              <el-form-item>
                <el-button type="primary" @click="handleSimulate">模拟干预效果</el-button>
                <el-button type="success" @click="handleRecommend">智能推荐干预方案</el-button>
                <el-button @click="resetForm">重置</el-button>
              </el-form-item>
            </el-form>
          </el-card>

          <!-- 智能推荐结果卡片 -->
          <el-card v-if="recommendationResult" style="margin-top: 20px;">
            <template #header>
              <div class="card-header">
                <el-icon><Star /></el-icon>
                <span>智能干预推荐方案</span>
                <el-tag v-if="recommendationResult.best_recommendation" type="success" style="margin-left: 10px;">
                  最优推荐
                </el-tag>
                <el-button 
                  type="text" 
                  @click="toggleRecommendation" 
                  style="margin-left: auto;"
                >
                  <el-icon v-if="recommendationExpanded"><ArrowUp /></el-icon>
                  <el-icon v-else><ArrowDown /></el-icon>
                  {{ recommendationExpanded ? '收起' : '展开' }}
                </el-button>
              </div>
            </template>
            <div v-if="recommendationExpanded" class="recommendation-content">
              <!-- 最优推荐方案 -->
              <div v-if="recommendationResult.best_recommendation" class="best-recommendation">
                <h3 class="section-title">🏆 最优推荐方案</h3>
                <el-card class="best-scenario-card" shadow="hover">
                  <div class="scenario-header">
                    <span class="scenario-name">{{ recommendationResult.best_recommendation.name }}</span>
                    <el-tag type="success">综合评分: {{ (recommendationResult.best_recommendation.score * 100).toFixed(1) }}分</el-tag>
                  </div>
                  <div class="scenario-details">
                    <el-row :gutter="20">
                      <el-col :span="6">
                        <div class="metric-item">
                          <div class="metric-label">总成本</div>
                          <div class="metric-value">¥{{ recommendationResult.best_recommendation.total_cost }}</div>
                        </div>
                      </el-col>
                      <el-col :span="6">
                        <div class="metric-item">
                          <div class="metric-label">风险降低</div>
                          <div class="metric-value success">{{ (recommendationResult.best_recommendation.risk_reduction * 100).toFixed(1) }}%</div>
                        </div>
                      </el-col>
                      <el-col :span="6">
                        <div class="metric-item">
                          <div class="metric-label">预期收益</div>
                          <div class="metric-value success">¥{{ recommendationResult.best_recommendation.expected_benefit.toFixed(0) }}</div>
                        </div>
                      </el-col>
                      <el-col :span="6">
                        <div class="metric-item">
                          <div class="metric-label">ROI</div>
                          <div class="metric-value" :class="recommendationResult.best_recommendation.roi > 0 ? 'success' : 'danger'">
                            {{ (recommendationResult.best_recommendation.roi * 100).toFixed(1) }}%
                          </div>
                        </div>
                      </el-col>
                    </el-row>
                    <div class="interventions-list">
                      <h4>包含的干预措施：</h4>
                      <el-tag 
                        v-for="(intervention, idx) in recommendationResult.best_recommendation.interventions" 
                        :key="idx"
                        style="margin: 5px;"
                        effect="dark"
                      >
                        {{ intervention.name }} (¥{{ intervention.cost }})
                      </el-tag>
                    </div>
                    <div v-if="recommendationResult.best_recommendation.synergy_bonus !== 0" class="synergy-info">
                      <el-alert
                        :title="`协同效应: ${recommendationResult.best_recommendation.synergy_bonus > 0 ? '+' : ''}${(recommendationResult.best_recommendation.synergy_bonus * 100).toFixed(1)}%`"
                        :type="recommendationResult.best_recommendation.synergy_bonus > 0 ? 'success' : 'info'"
                        :closable="false"
                        style="margin-top: 10px;"
                      />
                    </div>
                  </div>
                </el-card>
              </div>

              <!-- 方案对比图表 -->
              <div class="comparison-charts" style="margin-top: 30px;">
                <h3 class="section-title">📊 方案对比分析</h3>
                <el-row :gutter="20">
                  <el-col :span="12">
                    <div class="chart-section">
                      <h4>成本与收益对比</h4>
                      <div ref="costBenefitChart" class="chart"></div>
                    </div>
                  </el-col>
                  <el-col :span="12">
                    <div class="chart-section">
                      <h4>风险降低效果对比</h4>
                      <div ref="riskReductionChart" class="chart"></div>
                    </div>
                  </el-col>
                </el-row>
                <el-row :gutter="20" style="margin-top: 20px;">
                  <el-col :span="12">
                    <div class="chart-section">
                      <h4>ROI对比</h4>
                      <div ref="roiComparisonChart" class="chart"></div>
                    </div>
                  </el-col>
                  <el-col :span="12">
                    <div class="chart-section">
                      <h4>综合评分对比</h4>
                      <div ref="scoreComparisonChart" class="chart"></div>
                    </div>
                  </el-col>
                </el-row>
              </div>

              <!-- 所有方案列表 -->
              <div class="all-scenarios" style="margin-top: 30px;">
                <h3 class="section-title">📋 所有推荐方案</h3>
                <el-collapse>
                  <el-collapse-item 
                    v-for="(scenario, index) in recommendationResult.combination_scenarios" 
                    :key="index"
                    :title="`${index + 1}. ${scenario.name} (评分: ${(scenario.score * 100).toFixed(1)}分)`"
                  >
                    <div class="scenario-info">
                      <el-descriptions :column="3" border>
                        <el-descriptions-item label="总成本">¥{{ scenario.total_cost }}</el-descriptions-item>
                        <el-descriptions-item label="风险降低">{{ (scenario.risk_reduction * 100).toFixed(1) }}%</el-descriptions-item>
                        <el-descriptions-item label="最终流失概率">{{ (scenario.final_probability * 100).toFixed(1) }}%</el-descriptions-item>
                        <el-descriptions-item label="预期收益">¥{{ scenario.expected_benefit.toFixed(0) }}</el-descriptions-item>
                        <el-descriptions-item label="ROI">{{ (scenario.roi * 100).toFixed(1) }}%</el-descriptions-item>
                        <el-descriptions-item label="协同效应">{{ scenario.synergy_bonus ? (scenario.synergy_bonus * 100).toFixed(1) : 0 }}%</el-descriptions-item>
                      </el-descriptions>
                      <div class="interventions-tags" style="margin-top: 10px;">
                        <span style="margin-right: 10px;">干预措施:</span>
                        <el-tag 
                          v-for="(intervention, idx) in scenario.interventions" 
                          :key="idx"
                          size="small"
                          style="margin: 2px;"
                        >
                          {{ intervention.name }}
                        </el-tag>
                      </div>
                    </div>
                  </el-collapse-item>
                </el-collapse>
              </div>
            </div>
            <div v-else class="collapsed-message">
              <el-empty description="点击展开查看智能干预推荐方案" />
            </div>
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
import { ArrowUp, ArrowDown } from '@element-plus/icons-vue'

export default {
  name: 'Intervention',
  components: {
    ArrowUp,
    ArrowDown
  },
  data() {
    return {
      activeMenu: 'intervention',
      user: {
        username: '',
        role: ''
      },
      interventionForm: {
        customer_id: 'C' + Math.floor(Math.random() * 100000),
        original_probability: 0.78,
        actions: [],
        cost: 50,
        lifetime_value: 2000,
        budget: 200
      },
      simulationResult: null,
      recommendationResult: null,
      roiData: [],
      recommendationCharts: {},
      // 推荐方案展开/收起状态
      recommendationExpanded: true
    }
  },
  mounted() {
    // 从localStorage读取用户信息
    this.loadUserInfo()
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
    handleLogout() {
      localStorage.removeItem('token')
      localStorage.removeItem('user')
      this.$router.push('/login')
    },
    resetForm() {
      this.$refs.interventionForm.resetFields()
      this.simulationResult = null
      this.recommendationResult = null
      this.roiData = []
      // 清理推荐图表
      Object.values(this.recommendationCharts).forEach(chart => {
        if (chart) chart.dispose()
      })
      this.recommendationCharts = {}
    },
    handleRecommend() {
      // 调用后端API获取智能干预推荐
      const loadingMessage = this.$message({
        message: '正在分析最优干预方案，请稍候...',
        type: 'info',
        duration: 0,
        showClose: true
      })
      
      axios.post('http://localhost:8000/api/prediction/recommend/', {
        customer_id: this.interventionForm.customer_id,
        original_probability: this.interventionForm.original_probability,
        lifetime_value: this.interventionForm.lifetime_value,
        budget: this.interventionForm.budget
      }, {
        withCredentials: true
      })
        .then(response => {
          loadingMessage.close()
          if (response.data.status === 'success') {
            this.recommendationResult = response.data
            this.$message.success('智能推荐分析完成')
            this.$nextTick(() => {
              this.initRecommendationCharts()
            })
          } else {
            this.$message.error(response.data.message)
          }
        })
        .catch(error => {
          loadingMessage.close()
          console.error('智能推荐失败:', error)
          this.$message.error('智能推荐分析失败，请重试')
        })
    },
    initRecommendationCharts() {
      try {
        this.initCostBenefitChart()
        this.initRiskReductionChart()
        this.initRoiComparisonChart()
        this.initScoreComparisonChart()
      } catch (error) {
        console.error('Error initializing recommendation charts:', error)
      }
    },
    initCostBenefitChart() {
      if (!this.recommendationResult || !this.$refs.costBenefitChart) return
      
      const chart = echarts.init(this.$refs.costBenefitChart)
      this.recommendationCharts.costBenefit = chart
      
      const scenarios = this.recommendationResult.combination_scenarios
      const names = scenarios.map(s => s.name.length > 8 ? s.name.substring(0, 8) + '...' : s.name)
      const costs = scenarios.map(s => s.total_cost)
      const benefits = scenarios.map(s => s.expected_benefit)
      
      chart.setOption({
        tooltip: {
          trigger: 'axis',
          axisPointer: { type: 'shadow' }
        },
        legend: {
          data: ['成本', '预期收益'],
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
          data: names,
          axisLabel: { rotate: 30, fontSize: 10 }
        },
        yAxis: {
          type: 'value',
          axisLabel: { formatter: '¥{value}' }
        },
        series: [
          {
            name: '成本',
            type: 'bar',
            data: costs,
            itemStyle: { color: '#f56c6c' }
          },
          {
            name: '预期收益',
            type: 'bar',
            data: benefits,
            itemStyle: { color: '#67c23a' }
          }
        ]
      })
      
      window.addEventListener('resize', () => chart.resize())
    },
    initRiskReductionChart() {
      if (!this.recommendationResult || !this.$refs.riskReductionChart) return
      
      const chart = echarts.init(this.$refs.riskReductionChart)
      this.recommendationCharts.riskReduction = chart
      
      const scenarios = this.recommendationResult.combination_scenarios
      const names = scenarios.map(s => s.name.length > 8 ? s.name.substring(0, 8) + '...' : s.name)
      const riskReductions = scenarios.map(s => (s.risk_reduction * 100).toFixed(1))
      
      chart.setOption({
        tooltip: {
          trigger: 'axis',
          formatter: '{b}<br/>风险降低: {c}%'
        },
        grid: {
          left: '3%',
          right: '4%',
          bottom: '15%',
          containLabel: true
        },
        xAxis: {
          type: 'category',
          data: names,
          axisLabel: { rotate: 30, fontSize: 10 }
        },
        yAxis: {
          type: 'value',
          axisLabel: { formatter: '{value}%' }
        },
        series: [{
          type: 'bar',
          data: riskReductions,
          itemStyle: {
            color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
              { offset: 0, color: '#83bff6' },
              { offset: 0.5, color: '#188df0' },
              { offset: 1, color: '#188df0' }
            ])
          },
          label: {
            show: true,
            position: 'top',
            formatter: '{c}%'
          }
        }]
      })
      
      window.addEventListener('resize', () => chart.resize())
    },
    initRoiComparisonChart() {
      if (!this.recommendationResult || !this.$refs.roiComparisonChart) return
      
      const chart = echarts.init(this.$refs.roiComparisonChart)
      this.recommendationCharts.roiComparison = chart
      
      const scenarios = this.recommendationResult.combination_scenarios
      const names = scenarios.map(s => s.name.length > 8 ? s.name.substring(0, 8) + '...' : s.name)
      const rois = scenarios.map(s => (s.roi * 100).toFixed(1))
      
      chart.setOption({
        tooltip: {
          trigger: 'axis',
          formatter: '{b}<br/>ROI: {c}%'
        },
        grid: {
          left: '3%',
          right: '4%',
          bottom: '15%',
          containLabel: true
        },
        xAxis: {
          type: 'category',
          data: names,
          axisLabel: { rotate: 30, fontSize: 10 }
        },
        yAxis: {
          type: 'value',
          axisLabel: { formatter: '{value}%' }
        },
        series: [{
          type: 'bar',
          data: rois,
          itemStyle: {
            color: function(params) {
              return params.value >= 0 ? '#67c23a' : '#f56c6c'
            }
          },
          label: {
            show: true,
            position: 'top',
            formatter: '{c}%'
          }
        }]
      })
      
      window.addEventListener('resize', () => chart.resize())
    },
    initScoreComparisonChart() {
      if (!this.recommendationResult || !this.$refs.scoreComparisonChart) return
      
      const chart = echarts.init(this.$refs.scoreComparisonChart)
      this.recommendationCharts.scoreComparison = chart
      
      const scenarios = this.recommendationResult.combination_scenarios
      const names = scenarios.map(s => s.name.length > 8 ? s.name.substring(0, 8) + '...' : s.name)
      const scores = scenarios.map(s => (s.score * 100).toFixed(1))
      
      // 标记最优方案
      const bestIndex = 0 // 已经按评分排序，第一个是最优的
      
      chart.setOption({
        tooltip: {
          trigger: 'axis',
          formatter: '{b}<br/>综合评分: {c}分'
        },
        grid: {
          left: '3%',
          right: '4%',
          bottom: '15%',
          containLabel: true
        },
        xAxis: {
          type: 'category',
          data: names,
          axisLabel: { rotate: 30, fontSize: 10 }
        },
        yAxis: {
          type: 'value',
          max: 100,
          axisLabel: { formatter: '{value}分' }
        },
        series: [{
          type: 'bar',
          data: scores.map((score, index) => ({
            value: score,
            itemStyle: {
              color: index === bestIndex ? '#f7ba2a' : '#909399'
            }
          })),
          label: {
            show: true,
            position: 'top',
            formatter: '{c}分'
          }
        }]
      })
      
      window.addEventListener('resize', () => chart.resize())
    },
    handleSimulate() {
      // 调用后端API模拟干预效果
      const requestData = {
        customer_id: this.interventionForm.customer_id,
        original_probability: this.interventionForm.original_probability,
        actions: this.interventionForm.actions,
        cost: this.interventionForm.cost,
        lifetime_value: this.interventionForm.lifetime_value
      }
      
      axios.post('http://localhost:8000/api/prediction/simulate/', requestData, {
        withCredentials: true // 携带cookie，使用session认证
      })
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
          this.$message.error('模拟失败，请重试')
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
        
        // 显示选择的干预措施及其效果
        const selectedActions = this.interventionForm.actions || []
        const recommendedActions = this.simulationResult.recommended_actions || []
        
        // 合并选择的和推荐的干预措施
        const allActions = [...new Set([...selectedActions, ...recommendedActions.map(item => item.action)])]
        
        // 干预措施效果映射
        const actionEffects = {
          '提供合约续订折扣': 25,
          '提供免费技术支持': 15,
          '免费升级网速': 20,
          '个性化优惠活动': 18,
          '改进网络质量': 22,
          '优化客服体验': 18,
          '提高账单准确性': 15,
          '减少投诉处理时间': 12,
          '提供家庭套餐优惠': 10,
          '增加服务使用频率': 8,
          '优化支付方式': 5,
          '针对年轻客户的优惠': 7,
          '针对农村地区的服务优化': 9,
          '鼓励升级行为': 10,
          '提供设备保护服务': 7,
          '提供在线安全服务': 6
        }
        
        // 干预措施成本映射
        const actionCosts = {
          '提供合约续订折扣': 50,
          '提供免费技术支持': 30,
          '免费升级网速': 40,
          '个性化优惠活动': 55,
          '改进网络质量': 60,
          '优化客服体验': 45,
          '提高账单准确性': 35,
          '减少投诉处理时间': 40,
          '提供家庭套餐优惠': 50,
          '增加服务使用频率': 25,
          '优化支付方式': 20,
          '针对年轻客户的优惠': 35,
          '针对农村地区的服务优化': 45,
          '鼓励升级行为': 45,
          '提供设备保护服务': 30,
          '提供在线安全服务': 25
        }
        
        const actions = allActions.slice(0, 10) // 最多显示10个
        const impacts = actions.map(action => actionEffects[action] || 0)
        const costs = actions.map(action => actionCosts[action] || 0)
        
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
                color: function(params) {
                  // 选中的干预措施显示为绿色，推荐的显示为蓝色
                  return selectedActions.includes(actions[params.dataIndex]) ? '#67c23a' : '#409eff'
                }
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
    },
    toggleRecommendation() {
      // 切换推荐方案展开/收起状态
      this.recommendationExpanded = !this.recommendationExpanded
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

/* 智能推荐样式 */
.recommendation-content {
  padding: 20px;
}

.section-title {
  font-size: 18px;
  font-weight: bold;
  margin-bottom: 20px;
  color: #333;
  border-left: 4px solid #409eff;
  padding-left: 10px;
}

.best-recommendation {
  margin-bottom: 30px;
}

.best-scenario-card {
  background: linear-gradient(135deg, #f5f7fa 0%, #ffffff 100%);
  border: 2px solid #67c23a;
}

.scenario-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 20px;
  padding-bottom: 15px;
  border-bottom: 1px solid #e4e7ed;
}

.scenario-name {
  font-size: 20px;
  font-weight: bold;
  color: #303133;
}

.scenario-details {
  padding: 10px 0;
}

.metric-item {
  text-align: center;
  padding: 15px;
  background-color: #f5f7fa;
  border-radius: 8px;
}

.metric-label {
  font-size: 14px;
  color: #909399;
  margin-bottom: 8px;
}

.metric-value {
  font-size: 20px;
  font-weight: bold;
  color: #303133;
}

.metric-value.success {
  color: #67c23a;
}

.metric-value.danger {
  color: #f56c6c;
}

.interventions-list {
  margin-top: 20px;
  padding: 15px;
  background-color: #f5f7fa;
  border-radius: 8px;
}

.interventions-list h4 {
  margin-bottom: 10px;
  color: #606266;
}

.synergy-info {
  margin-top: 15px;
}

.comparison-charts {
  margin-top: 30px;
}

.chart-section {
  background-color: #f9f9f9;
  padding: 15px;
  border-radius: 8px;
  margin-bottom: 20px;
}

.chart-section h4 {
  margin-top: 0;
  margin-bottom: 15px;
  color: #606266;
  font-size: 14px;
}

.chart {
  width: 100%;
  height: 250px;
}

.all-scenarios {
  margin-top: 30px;
}

.scenario-info {
  padding: 15px;
}

.interventions-tags {
  margin-top: 10px;
}

.collapsed-message {
  padding: 40px 20px;
  text-align: center;
}
</style>