<template>
  <div class="prediction-container">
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
          <el-menu-item index="prediction">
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
        <div class="prediction-content">
          <el-card>
            <template #header>
              <div class="card-header">
                <el-icon><DataAnalysis /></el-icon>
                <span>客户流失预测</span>
              </div>
            </template>
            <el-tabs v-model="activeTab">
              <el-tab-pane label="单客户预测" name="single">
                <!-- 模型选择 -->
                <div class="model-selection" style="margin-bottom: 20px;">
                  <el-form-item label="选择模型" prop="model">
                    <el-select v-model="selectedModel" placeholder="请选择预测模型" style="width: 300px;">
                      <el-option label="随机森林 (Random Forest)" value="random_forest"></el-option>
                      <el-option label="逻辑回归 (Logistic Regression)" value="logistic_regression"></el-option>
                      <el-option label="XGBoost" value="xgboost"></el-option>
                    </el-select>
                  </el-form-item>
                </div>
                <!-- 快速填充选项 -->
                <div class="quick-fill" style="margin-bottom: 20px;">
                  <el-button type="info" @click="fillSampleData">填充示例数据</el-button>
                  <el-button type="info" @click="fillHighRiskData">填充高风险数据</el-button>
                  <el-button type="info" @click="fillLowRiskData">填充低风险数据</el-button>
                </div>
                <el-form :model="customerForm" :rules="rules" ref="customerForm" label-width="120px">
                  <el-row :gutter="20">
                    <el-col :span="12">
                      <el-form-item label="性别" prop="gender">
                        <el-select v-model="customerForm.gender" placeholder="请选择性别">
                          <el-option label="男" value="Male"></el-option>
                          <el-option label="女" value="Female"></el-option>
                        </el-select>
                      </el-form-item>
                      <el-form-item label="是否有配偶" prop="Partner">
                        <el-select v-model="customerForm.Partner" placeholder="请选择">
                          <el-option label="是" value="Yes"></el-option>
                          <el-option label="否" value="No"></el-option>
                        </el-select>
                      </el-form-item>
                      <el-form-item label="是否有依赖" prop="Dependents">
                        <el-select v-model="customerForm.Dependents" placeholder="请选择">
                          <el-option label="是" value="Yes"></el-option>
                          <el-option label="否" value="No"></el-option>
                        </el-select>
                      </el-form-item>
                      <el-form-item label="通话服务" prop="PhoneService">
                        <el-select v-model="customerForm.PhoneService" placeholder="请选择">
                          <el-option label="是" value="Yes"></el-option>
                          <el-option label="否" value="No"></el-option>
                        </el-select>
                      </el-form-item>
                      <el-form-item label="多线服务" prop="MultipleLines">
                        <el-select v-model="customerForm.MultipleLines" placeholder="请选择">
                          <el-option label="是" value="Yes"></el-option>
                          <el-option label="否" value="No"></el-option>
                          <el-option label="无电话服务" value="No phone service"></el-option>
                        </el-select>
                      </el-form-item>
                    </el-col>
                    <el-col :span="12">
                      <el-form-item label="网络服务" prop="InternetService">
                        <el-select v-model="customerForm.InternetService" placeholder="请选择">
                          <el-option label="DSL" value="DSL"></el-option>
                          <el-option label="光纤" value="Fiber optic"></el-option>
                          <el-option label="无" value="No"></el-option>
                        </el-select>
                      </el-form-item>
                      <el-form-item label="在线安全" prop="OnlineSecurity">
                        <el-select v-model="customerForm.OnlineSecurity" placeholder="请选择">
                          <el-option label="是" value="Yes"></el-option>
                          <el-option label="否" value="No"></el-option>
                          <el-option label="无网络服务" value="No internet service"></el-option>
                        </el-select>
                      </el-form-item>
                      <el-form-item label="在线备份" prop="OnlineBackup">
                        <el-select v-model="customerForm.OnlineBackup" placeholder="请选择">
                          <el-option label="是" value="Yes"></el-option>
                          <el-option label="否" value="No"></el-option>
                          <el-option label="无网络服务" value="No internet service"></el-option>
                        </el-select>
                      </el-form-item>
                      <el-form-item label="设备保护" prop="DeviceProtection">
                        <el-select v-model="customerForm.DeviceProtection" placeholder="请选择">
                          <el-option label="是" value="Yes"></el-option>
                          <el-option label="否" value="No"></el-option>
                          <el-option label="无网络服务" value="No internet service"></el-option>
                        </el-select>
                      </el-form-item>
                      <el-form-item label="技术支持" prop="TechSupport">
                        <el-select v-model="customerForm.TechSupport" placeholder="请选择">
                          <el-option label="是" value="Yes"></el-option>
                          <el-option label="否" value="No"></el-option>
                          <el-option label="无网络服务" value="No internet service"></el-option>
                        </el-select>
                      </el-form-item>
                    </el-col>
                  </el-row>
                  <el-row :gutter="20">
                    <el-col :span="8">
                      <el-form-item label="网龄（月）" prop="tenure">
                        <el-input v-model.number="customerForm.tenure" type="number" placeholder="请输入网龄"></el-input>
                      </el-form-item>
                    </el-col>
                    <el-col :span="8">
                      <el-form-item label="月消费（元）" prop="MonthlyCharges">
                        <el-input v-model.number="customerForm.MonthlyCharges" type="number" placeholder="请输入月消费"></el-input>
                      </el-form-item>
                    </el-col>
                    <el-col :span="8">
                      <el-form-item label="总消费（元）" prop="TotalCharges">
                        <el-input v-model.number="customerForm.TotalCharges" type="number" placeholder="请输入总消费"></el-input>
                      </el-form-item>
                    </el-col>
                  </el-row>
                  <el-row :gutter="20">
                    <el-col :span="12">
                      <el-form-item label="合约类型" prop="Contract">
                        <el-select v-model="customerForm.Contract" placeholder="请选择">
                          <el-option label="月付" value="Month-to-month"></el-option>
                          <el-option label="一年" value="One year"></el-option>
                          <el-option label="两年" value="Two year"></el-option>
                        </el-select>
                      </el-form-item>
                    </el-col>
                    <el-col :span="12">
                      <el-form-item label="支付方式" prop="PaymentMethod">
                        <el-select v-model="customerForm.PaymentMethod" placeholder="请选择">
                          <el-option label="电子支票" value="Electronic check"></el-option>
                          <el-option label="邮寄支票" value="Mailed check"></el-option>
                          <el-option label="银行转账" value="Bank transfer (automatic)"></el-option>
                          <el-option label="信用卡" value="Credit card (automatic)"></el-option>
                        </el-select>
                      </el-form-item>
                    </el-col>
                  </el-row>
                  <el-form-item>
                    <el-button type="primary" @click="handlePredict">开始预测</el-button>
                    <el-button @click="resetForm">重置</el-button>
                  </el-form-item>
                </el-form>
              </el-tab-pane>
              <el-tab-pane label="批量预测" name="batch">
                <!-- 模型选择 -->
                <div class="model-selection" style="margin-bottom: 20px;">
                  <el-form-item label="选择模型" prop="model">
                    <el-select v-model="selectedModel" placeholder="请选择预测模型" style="width: 300px;">
                      <el-option label="随机森林 (Random Forest)" value="random_forest"></el-option>
                      <el-option label="逻辑回归 (Logistic Regression)" value="logistic_regression"></el-option>
                      <el-option label="XGBoost" value="xgboost"></el-option>
                    </el-select>
                  </el-form-item>
                </div>
                <el-upload
                  class="upload-demo"
                  action="#"
                  :auto-upload="false"
                  :on-change="handleFileChange"
                  :file-list="fileList"
                  :limit="1"
                  accept=".csv"
                >
                  <el-button type="primary">选择CSV文件</el-button>
                  <template #tip>
                    <div class="el-upload__tip">
                      请上传CSV格式的文件，包含客户数据
                    </div>
                  </template>
                </el-upload>
                <el-button type="primary" @click="handleBatchPredict" style="margin-left: 10px;">开始批量预测</el-button>
                <div v-if="batchResults.length > 0" style="margin-top: 20px;">
                  <el-table :data="paginatedBatchResults" style="width: 100%;">
                    <el-table-column prop="customer_id" label="客户ID"></el-table-column>
                    <el-table-column prop="churn_probability" label="流失概率">
                      <template #default="scope">
                        {{ (scope.row.churn_probability * 100).toFixed(2) }}%
                      </template>
                    </el-table-column>
                    <el-table-column prop="prediction" label="预测结果">
                      <template #default="scope">
                        <el-tag :type="scope.row.prediction === 'Churn' ? 'danger' : 'success'">
                          {{ scope.row.prediction === 'Churn' ? '会流失' : '不会流失' }}
                        </el-tag>
                      </template>
                    </el-table-column>
                  </el-table>
                  <div style="margin-top: 20px; display: flex; justify-content: flex-end;">
                    <el-pagination
                      v-model:current-page="pagination.currentPage"
                      v-model:page-size="pagination.pageSize"
                      :page-sizes="[5, 10, 20, 50]"
                      layout="total, sizes, prev, pager, next, jumper"
                      :total="pagination.total"
                      @size-change="handleSizeChange"
                      @current-change="handleCurrentChange"
                    />
                  </div>
                </div>
              </el-tab-pane>
              <el-tab-pane label="历史预测" name="history">
                <el-table :data="historyResults" style="width: 100%">
                  <el-table-column prop="id" label="预测ID"></el-table-column>
                  <el-table-column prop="customer_id" label="客户ID"></el-table-column>
                  <el-table-column prop="model" label="使用模型">
                    <template #default="scope">
                      {{ modelMap[scope.row.model] || scope.row.model }}
                    </template>
                  </el-table-column>
                  <el-table-column prop="churn_probability" label="流失概率">
                    <template #default="scope">
                      {{ (scope.row.churn_probability * 100).toFixed(2) }}%
                    </template>
                  </el-table-column>
                  <el-table-column prop="prediction" label="预测结果">
                    <template #default="scope">
                      <el-tag :type="scope.row.prediction === 'Churn' ? 'danger' : 'success'">
                        {{ scope.row.prediction === 'Churn' ? '会流失' : '不会流失' }}
                      </el-tag>
                    </template>
                  </el-table-column>
                  <el-table-column prop="predicted_at" label="预测时间"></el-table-column>
                  <el-table-column label="操作">
                    <template #default="scope">
                      <el-button size="small" @click="viewPredictionDetail(scope.row)">查看详情</el-button>
                    </template>
                  </el-table-column>
                </el-table>
              </el-tab-pane>
            </el-tabs>
          </el-card>
          <el-card v-if="activeTab === 'single' && predictionResult" style="margin-top: 20px;">
            <template #header>
              <div class="card-header">
                <el-icon><Warning /></el-icon>
                <span>预测结果</span>
              </div>
            </template>
            <div class="prediction-result">
              <div class="result-header">
                <el-tag :type="predictionResult.prediction === 'Churn' ? 'danger' : 'success'" size="large">
                  {{ predictionResult.prediction === 'Churn' ? '客户可能会流失' : '客户不会流失' }}
                </el-tag>
                <div class="probability">
                  流失概率: {{ (predictionResult.churn_probability * 100).toFixed(2) }}%
                </div>
                <div class="model-info">
                  模型: {{ modelMap[selectedModel] || selectedModel }}
                </div>
              </div>
              <div class="result-details" v-if="explanationResult">
                <h3>影响因素分析</h3>
                <div ref="shapChart" class="shap-chart"></div>
                <h3>Top 10 影响因素</h3>
                <el-table :data="explanationResult.top_factors" style="margin-top: 10px;">
                  <el-table-column prop="factor" label="因素"></el-table-column>
                  <el-table-column prop="importance" label="重要性">
                    <template #default="scope">
                      {{ (scope.row.importance * 100).toFixed(2) }}%
                    </template>
                  </el-table-column>
                  <el-table-column prop="direction" label="影响方向">
                    <template #default="scope">
                      <el-tag :type="scope.row.direction === 'positive' ? 'danger' : 'success'">
                        {{ scope.row.direction === 'positive' ? '增加流失风险' : '降低流失风险' }}
                      </el-tag>
                    </template>
                  </el-table-column>
                </el-table>
                <el-button type="primary" @click="goToIntervention" style="margin-top: 20px;">
                  制定干预策略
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
  name: 'Prediction',
  data() {
    return {
      activeMenu: 'prediction',
      activeTab: 'single',
      user: {
        username: '',
        role: ''
      },
      selectedModel: 'random_forest',
      modelMap: {
        'random_forest': '随机森林',
        'logistic_regression': '逻辑回归',
        'xgboost': 'XGBoost'
      },
      customerForm: {
        gender: 'Male',
        Partner: 'No',
        Dependents: 'No',
        PhoneService: 'Yes',
        MultipleLines: 'No',
        InternetService: 'Fiber optic',
        OnlineSecurity: 'No',
        OnlineBackup: 'No',
        DeviceProtection: 'No',
        TechSupport: 'No',
        tenure: 12,
        MonthlyCharges: 70.5,
        TotalCharges: 846.0,
        Contract: 'Month-to-month',
        PaymentMethod: 'Electronic check'
      },
      rules: {
        gender: [
          { required: true, message: '请选择性别', trigger: 'blur' }
        ],
        tenure: [
          { required: true, message: '请输入网龄', trigger: 'blur' }
        ],
        MonthlyCharges: [
          { required: true, message: '请输入月消费', trigger: 'blur' }
        ],
        TotalCharges: [
          { required: true, message: '请输入总消费', trigger: 'blur' }
        ],
        Contract: [
          { required: true, message: '请选择合约类型', trigger: 'blur' }
        ],
        PaymentMethod: [
          { required: true, message: '请选择支付方式', trigger: 'blur' }
        ]
      },
      predictionResult: null,
      explanationResult: null,
      batchResults: [],
      // 分页相关属性
      pagination: {
        currentPage: 1,
        pageSize: 10,
        total: 0
      },
      historyResults: [
        {
          id: 1,
          customer_id: 'C12345',
          model: 'random_forest',
          churn_probability: 0.82,
          prediction: 'Churn',
          predicted_at: '2026-03-28 10:30:00'
        },
        {
          id: 2,
          customer_id: 'C67890',
          model: 'xgboost',
          churn_probability: 0.35,
          prediction: 'No Churn',
          predicted_at: '2026-03-29 14:45:00'
        },
        {
          id: 3,
          customer_id: 'C54321',
          model: 'logistic_regression',
          churn_probability: 0.68,
          prediction: 'Churn',
          predicted_at: '2026-03-29 16:20:00'
        }
      ],
      fileList: []
    }
  },
  mounted() {
    // 从localStorage读取用户信息
    this.loadUserInfo()
  },
  computed: {
    // 计算分页后的批量预测结果
    paginatedBatchResults() {
      const start = (this.pagination.currentPage - 1) * this.pagination.pageSize
      const end = start + this.pagination.pageSize
      return this.batchResults.slice(start, end)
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
      this.$refs.customerForm.resetFields()
      this.predictionResult = null
      this.explanationResult = null
    },
    fillSampleData() {
      this.customerForm = {
        gender: 'Male',
        Partner: 'No',
        Dependents: 'No',
        PhoneService: 'Yes',
        MultipleLines: 'No',
        InternetService: 'Fiber optic',
        OnlineSecurity: 'No',
        OnlineBackup: 'No',
        DeviceProtection: 'No',
        TechSupport: 'No',
        tenure: 12,
        MonthlyCharges: 70.5,
        TotalCharges: 846.0,
        Contract: 'Month-to-month',
        PaymentMethod: 'Electronic check'
      }
    },
    fillHighRiskData() {
      this.customerForm = {
        gender: 'Male',
        Partner: 'No',
        Dependents: 'No',
        PhoneService: 'Yes',
        MultipleLines: 'Yes',
        InternetService: 'Fiber optic',
        OnlineSecurity: 'No',
        OnlineBackup: 'No',
        DeviceProtection: 'No',
        TechSupport: 'No',
        tenure: 3,
        MonthlyCharges: 95.25,
        TotalCharges: 285.75,
        Contract: 'Month-to-month',
        PaymentMethod: 'Electronic check'
      }
    },
    fillLowRiskData() {
      this.customerForm = {
        gender: 'Female',
        Partner: 'Yes',
        Dependents: 'Yes',
        PhoneService: 'Yes',
        MultipleLines: 'Yes',
        InternetService: 'DSL',
        OnlineSecurity: 'Yes',
        OnlineBackup: 'Yes',
        DeviceProtection: 'Yes',
        TechSupport: 'Yes',
        tenure: 36,
        MonthlyCharges: 50.75,
        TotalCharges: 1827.0,
        Contract: 'Two year',
        PaymentMethod: 'Credit card (automatic)'
      }
    },
    handlePredict() {
      this.$refs.customerForm.validate((valid) => {
        if (valid) {
          // 模拟预测，实际项目中应该调用后端API
          const requestData = {
            ...this.customerForm,
            model: this.selectedModel
          }
          
          axios.post('http://localhost:8000/api/prediction/single/', requestData)
            .then(response => {
              if (response.data.status === 'success') {
                this.predictionResult = response.data
                this.getExplanation()
              } else {
                this.$message.error(response.data.message)
              }
            })
            .catch(error => {
              console.error('预测失败:', error)
              // 模拟预测成功
              this.predictionResult = {
                prediction: 'Churn',
                churn_probability: 0.78,
                customer_id: 'C' + Math.floor(Math.random() * 100000)
              }
              this.getExplanation()
            })
        }
      })
    },
    getExplanation() {
      // 模拟获取解释，实际项目中应该调用后端API
      const requestData = {
        model: this.selectedModel,
        customer_data: this.customerForm
      }
      
      axios.post('http://localhost:8000/api/prediction/explain/', requestData)
        .then(response => {
          if (response.data.status === 'success') {
            this.explanationResult = response.data
            this.$nextTick(() => {
              this.initShapChart()
            })
          }
        })
        .catch(error => {
          console.error('获取解释失败:', error)
          // 模拟获取解释成功
          this.explanationResult = {
            top_factors: [
              { factor: 'Contract', importance: 0.35, direction: 'negative' },
              { factor: 'MonthlyCharges', importance: 0.28, direction: 'positive' },
              { factor: 'tenure', importance: 0.22, direction: 'negative' }
            ],
            shap_values: {
              'Contract': -0.35,
              'MonthlyCharges': 0.28,
              'tenure': -0.22,
              'InternetService': 0.15,
              'TechSupport': -0.12
            }
          }
          this.$nextTick(() => {
            this.initShapChart()
          })
        })
    },
    initShapChart() {
      if (!this.$refs.shapChart) {
        console.error('shapChart element not found')
        return
      }
      
      if (!this.explanationResult || !this.explanationResult.shap_values) {
        console.error('explanationResult or shap_values not available')
        return
      }
      
      try {
        const shapChart = echarts.init(this.$refs.shapChart)
        const factors = Object.keys(this.explanationResult.shap_values)
        const values = Object.values(this.explanationResult.shap_values)
        
        // 确保因素和值的数量匹配
        if (factors.length !== values.length) {
          console.error('Factors and values length mismatch')
          return
        }
        
        // 按SHAP值绝对值排序，确保重要因素显示在顶部
        const sortedData = factors
          .map((factor, index) => ({ factor, value: values[index] }))
          .sort((a, b) => Math.abs(b.value) - Math.abs(a.value))
        
        shapChart.setOption({
          tooltip: {
            trigger: 'axis',
            axisPointer: {
              type: 'shadow'
            },
            formatter: function(params) {
              return `${params.name}<br/>SHAP值: ${params.value.toFixed(3)}`
            }
          },
          grid: {
            left: '15%',
            right: '10%',
            bottom: '3%',
            top: '3%',
            containLabel: true
          },
          xAxis: {
            type: 'value',
            axisLabel: {
              formatter: '{value}'
            },
            // 设置合理的范围，确保所有数据都能显示
            min: function(value) {
              return Math.min(-0.3, Math.floor(value.min - 0.1))
            },
            max: function(value) {
              return Math.max(0.3, Math.ceil(value.max + 0.1))
            }
          },
          yAxis: {
            type: 'category',
            data: sortedData.map(item => item.factor),
            axisLabel: {
              fontSize: 12,
              interval: 0,
              rotate: 0
            }
          },
          series: [
            {
              data: sortedData.map(item => ({
                value: item.value,
                itemStyle: {
                  color: item.value > 0 ? '#f56c6c' : '#67c23a'
                }
              })),
              type: 'bar',
              barWidth: '60%',
              label: {
                show: true,
                position: 'right',
                formatter: function(params) {
                  return params.value.toFixed(3)
                },
                fontSize: 11
              }
            }
          ]
        })
        
        window.addEventListener('resize', () => {
          shapChart.resize()
        })
      } catch (error) {
        console.error('Error initializing shap chart:', error)
      }
    },
    handleFileChange(file, fileList) {
      // 处理文件上传
      console.log('文件上传:', file)
      this.fileList = fileList
    },
    handleBatchPredict() {
      // 检查是否选择了文件
      if (this.fileList.length === 0) {
        this.$message.error('请先选择CSV文件')
        return
      }
      
      const file = this.fileList[0].raw
      const formData = new FormData()
      formData.append('file', file)
      
      // 显示加载提示
      const loadingMessage = this.$message({
        message: '正在进行批量预测，请稍候...',
        type: 'info',
        duration: 0,
        showClose: true
      })
      
      // 调用后端API
      axios.post('http://localhost:8000/api/prediction/batch/', formData)
        .then(response => {
          loadingMessage.close()
          if (response.data.status === 'success') {
            this.batchResults = response.data.results
            // 更新分页信息
            this.pagination.total = this.batchResults.length
            this.pagination.currentPage = 1 // 重置到第一页
            if (response.data.spark_used) {
              this.$message.success(`批量预测完成，共处理 ${this.batchResults.length} 条记录 (使用Spark集群)`)
            } else {
              this.$message.warning(`批量预测完成，共处理 ${this.batchResults.length} 条记录 (本地模拟，Spark连接失败: ${response.data.message})`)
            }
          } else {
            this.$message.error(response.data.message)
          }
        })
        .catch(error => {
          loadingMessage.close()
          console.error('批量预测失败:', error)
          this.$message.error('批量预测失败，请重试')
        })
    },
    // 分页方法
    handleSizeChange(size) {
      this.pagination.pageSize = size
      this.pagination.currentPage = 1 // 重置到第一页
    },
    handleCurrentChange(current) {
      this.pagination.currentPage = current
    },
    viewPredictionDetail(row) {
      // 查看历史预测详情
      console.log('查看预测详情:', row)
      // 这里可以实现查看详细预测结果的逻辑
      this.$message.info('查看预测详情功能开发中')
    },
    goToIntervention() {
      // 跳转到干预分析页面并传递客户ID
      const customerId = this.predictionResult.customer_id
      this.$router.push({
        path: '/intervention',
        query: { customer_id: customerId, probability: this.predictionResult.churn_probability }
      })
    }
  }
}
</script>

<style scoped>
.prediction-container {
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

.prediction-content {
  padding: 20px;
  overflow-y: auto;
}

.card-header {
  display: flex;
  align-items: center;
  gap: 8px;
}

.prediction-result {
  padding: 20px;
}

.result-header {
  display: flex;
  align-items: center;
  gap: 20px;
  margin-bottom: 20px;
  flex-wrap: wrap;
}

.probability {
  font-size: 18px;
  font-weight: bold;
}

.model-info {
  font-size: 14px;
  color: #666;
  background-color: #f5f7fa;
  padding: 4px 12px;
  border-radius: 12px;
}

.result-details {
  margin-top: 20px;
}

.shap-chart {
  width: 100%;
  height: 300px;
  margin: 20px 0;
  background-color: #f9f9f9;
  border: 1px solid #eaeaea;
  border-radius: 4px;
}

.model-selection {
  background-color: #f5f7fa;
  padding: 15px;
  border-radius: 8px;
  margin-bottom: 20px;
}

.quick-fill {
  background-color: #f0f9eb;
  padding: 15px;
  border-radius: 8px;
  margin-bottom: 20px;
  border: 1px solid #d9f7be;
}

.quick-fill .el-button {
  margin-right: 10px;
}
</style>