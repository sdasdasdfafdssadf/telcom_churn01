<template>
  <div class="data-management-container">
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
          <el-menu-item index="intervention" @click="$router.push('/intervention')">
            <el-icon><MagicStick /></el-icon>
            <span>干预分析</span>
          </el-menu-item>
          <el-menu-item index="data">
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
        <div class="data-content">
          <el-card>
            <template #header>
              <div class="card-header">
                <el-icon><Collection /></el-icon>
                <span>数据管理</span>
              </div>
            </template>
            <el-tabs v-model="activeTab">
              <el-tab-pane label="数据上传" name="upload">
                <el-upload
                  class="upload-demo"
                  action="#"
                  :auto-upload="false"
                  :on-change="handleFileChange"
                  :show-file-list="true"
                >
                  <el-button type="primary">选择文件</el-button>
                  <template #tip>
                    <div class="el-upload__tip">
                      请上传CSV格式的数据文件
                    </div>
                  </template>
                </el-upload>
                <el-button type="primary" @click="handleUpload" style="margin-top: 10px;">上传数据</el-button>
              </el-tab-pane>
              <el-tab-pane label="数据列表" name="list">
                <el-table :data="datasets" style="width: 100%">
                  <el-table-column prop="id" label="ID"></el-table-column>
                  <el-table-column prop="name" label="文件名"></el-table-column>
                  <el-table-column prop="records" label="记录数"></el-table-column>
                  <el-table-column prop="upload_date" label="上传日期"></el-table-column>
                  <el-table-column label="操作">
                    <template #default="scope">
                      <el-button size="small" @click="processData(scope.row.id)">处理</el-button>
                      <el-button size="small" type="danger" @click="deleteData(scope.row.id)">删除</el-button>
                      <el-button size="small" @click="viewData(scope.row)">查看内容</el-button>
                    </template>
                  </el-table-column>
                </el-table>
                <el-card v-if="selectedDataset" style="margin-top: 20px;">
                  <template #header>
                    <div class="card-header">
                      <el-icon><Document /></el-icon>
                      <span>{{ selectedDataset.name }} - 数据内容</span>
                    </div>
                  </template>
                  <div class="data-content-view">
                    <el-table :data="datasetContent" style="width: 100%" :max-height="400">
                      <el-table-column v-for="(value, key) in datasetContent[0] || {}" :key="key" :prop="key" :label="key"></el-table-column>
                    </el-table>
                    <div class="pagination" style="margin-top: 10px; text-align: right;">
                      <el-pagination
                        @size-change="handleSizeChange"
                        @current-change="handleCurrentChange"
                        :current-page="currentPage"
                        :page-sizes="[10, 20, 50, 100]"
                        :page-size="pageSize"
                        layout="total, sizes, prev, pager, next, jumper"
                        :total="totalItems"
                      ></el-pagination>
                    </div>
                  </div>
                </el-card>
              </el-tab-pane>
              <el-tab-pane label="数据统计" name="stats">
                <el-card>
                  <template #header>
                    <div class="card-header">
                      <el-icon><DataAnalysis /></el-icon>
                      <span>数据统计</span>
                    </div>
                  </template>
                  <div class="stats-container">
                    <el-row :gutter="20">
                      <el-col :span="8">
                        <div class="stat-item">
                          <div class="stat-label">总客户数</div>
                          <div class="stat-value">{{ stats.total_customers }}</div>
                        </div>
                      </el-col>
                      <el-col :span="8">
                        <div class="stat-item">
                          <div class="stat-label">流失率</div>
                          <div class="stat-value danger">{{ (stats.churn_rate * 100).toFixed(2) }}%</div>
                        </div>
                      </el-col>
                      <el-col :span="8">
                        <div class="stat-item">
                          <div class="stat-label">平均月消费</div>
                          <div class="stat-value">¥{{ stats.average_monthly_charges.toFixed(2) }}</div>
                        </div>
                      </el-col>
                    </el-row>
                    <div class="chart-container" style="margin-top: 20px;">
                      <div ref="contractChart" class="chart"></div>
                    </div>
                  </div>
                </el-card>
              </el-tab-pane>
            </el-tabs>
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
  name: 'DataManagement',
  data() {
    return {
      activeMenu: 'data',
      activeTab: 'upload',
      user: {
        username: 'admin',
        role: 'admin'
      },
      datasets: [
        { id: 1, name: 'Telco-Customer-Churn.csv', records: 7043, upload_date: '2026-03-29' },
        { id: 2, name: 'processed_data.parquet', records: 7043, upload_date: '2026-03-29' }
      ],
      stats: {
        total_customers: 7043,
        churn_rate: 0.2654,
        average_monthly_charges: 64.76,
        contract_distribution: {
          'Month-to-month': 0.5507,
          'One year': 0.3322,
          'Two year': 0.1171
        }
      },
      selectedDataset: null,
      datasetContent: [],
      currentPage: 1,
      pageSize: 10,
      totalItems: 0
    }
  },
  mounted() {
    // 初始时如果当前是stats标签页，则初始化图表
    if (this.activeTab === 'stats') {
      this.$nextTick(() => {
        this.initCharts()
      })
    }
  },
  watch: {
    activeTab(newTab) {
      if (newTab === 'stats') {
        this.$nextTick(() => {
          this.initCharts()
        })
      }
    }
  },
  methods: {
    handleLogout() {
      localStorage.removeItem('token')
      localStorage.removeItem('user')
      this.$router.push('/login')
    },
    handleFileChange(file) {
      console.log('文件上传:', file)
    },
    handleUpload() {
      this.$message.success('数据上传成功')
    },
    processData(id) {
      this.$message.success('数据处理成功')
    },
    deleteData(id) {
      this.$confirm('确定要删除这个数据集吗？', '提示', {
        confirmButtonText: '确定',
        cancelButtonText: '取消',
        type: 'warning'
      }).then(() => {
        this.$message.success('删除成功')
      }).catch(() => {
        this.$message.info('已取消删除')
      })
    },
    viewData(dataset) {
      this.selectedDataset = dataset
      this.currentPage = 1
      this.pageSize = 10
      // 模拟获取数据内容，实际项目中应该调用后端API
      this.getDatasetContent()
    },
    getDatasetContent() {
      // 模拟数据内容
      this.datasetContent = [
        {
          customerID: '7590-VHVEG',
          gender: 'Female',
          SeniorCitizen: 0,
          Partner: 'Yes',
          Dependents: 'No',
          tenure: 1,
          PhoneService: 'No',
          MultipleLines: 'No phone service',
          InternetService: 'DSL',
          OnlineSecurity: 'No',
          OnlineBackup: 'Yes',
          DeviceProtection: 'No',
          TechSupport: 'No',
          StreamingTV: 'No',
          StreamingMovies: 'No',
          Contract: 'Month-to-month',
          PaperlessBilling: 'Yes',
          PaymentMethod: 'Electronic check',
          MonthlyCharges: 29.85,
          TotalCharges: 29.85,
          Churn: 'No'
        },
        {
          customerID: '5575-GNVDE',
          gender: 'Male',
          SeniorCitizen: 0,
          Partner: 'No',
          Dependents: 'No',
          tenure: 34,
          PhoneService: 'Yes',
          MultipleLines: 'No',
          InternetService: 'DSL',
          OnlineSecurity: 'Yes',
          OnlineBackup: 'No',
          DeviceProtection: 'Yes',
          TechSupport: 'No',
          StreamingTV: 'No',
          StreamingMovies: 'No',
          Contract: 'One year',
          PaperlessBilling: 'No',
          PaymentMethod: 'Mailed check',
          MonthlyCharges: 56.95,
          TotalCharges: 1889.5,
          Churn: 'No'
        },
        {
          customerID: '3668-QPYBK',
          gender: 'Male',
          SeniorCitizen: 0,
          Partner: 'No',
          Dependents: 'No',
          tenure: 2,
          PhoneService: 'Yes',
          MultipleLines: 'No',
          InternetService: 'Fiber optic',
          OnlineSecurity: 'No',
          OnlineBackup: 'No',
          DeviceProtection: 'No',
          TechSupport: 'No',
          StreamingTV: 'Yes',
          StreamingMovies: 'Yes',
          Contract: 'Month-to-month',
          PaperlessBilling: 'Yes',
          PaymentMethod: 'Electronic check',
          MonthlyCharges: 53.85,
          TotalCharges: 108.15,
          Churn: 'Yes'
        },
        {
          customerID: '7795-CFOCW',
          gender: 'Female',
          SeniorCitizen: 0,
          Partner: 'Yes',
          Dependents: 'No',
          tenure: 45,
          PhoneService: 'No',
          MultipleLines: 'No phone service',
          InternetService: 'DSL',
          OnlineSecurity: 'Yes',
          OnlineBackup: 'Yes',
          DeviceProtection: 'Yes',
          TechSupport: 'No',
          StreamingTV: 'No',
          StreamingMovies: 'No',
          Contract: 'One year',
          PaperlessBilling: 'No',
          PaymentMethod: 'Bank transfer (automatic)',
          MonthlyCharges: 42.30,
          TotalCharges: 1840.75,
          Churn: 'No'
        },
        {
          customerID: '9237-HQITU',
          gender: 'Male',
          SeniorCitizen: 0,
          Partner: 'Yes',
          Dependents: 'Yes',
          tenure: 2, 
          PhoneService: 'Yes',
          MultipleLines: 'Yes',
          InternetService: 'Fiber optic',
          OnlineSecurity: 'No',
          OnlineBackup: 'No',
          DeviceProtection: 'Yes',
          TechSupport: 'No',
          StreamingTV: 'Yes',
          StreamingMovies: 'No',
          Contract: 'Month-to-month',
          PaperlessBilling: 'Yes',
          PaymentMethod: 'Electronic check',
          MonthlyCharges: 70.70,
          TotalCharges: 151.65,
          Churn: 'Yes'
        }
      ]
      this.totalItems = this.datasetContent.length
    },
    handleSizeChange(size) {
      this.pageSize = size
      this.currentPage = 1
      this.getDatasetContent()
    },
    handleCurrentChange(current) {
      this.currentPage = current
      this.getDatasetContent()
    },
    initCharts() {
      try {
        if (!this.$refs.contractChart) {
          console.error('contractChart element not found')
          return
        }
        const contractChart = echarts.init(this.$refs.contractChart)
        const data = Object.entries(this.stats.contract_distribution)
        
        contractChart.setOption({
          tooltip: {
            trigger: 'item'
          },
          legend: {
            orient: 'vertical',
            left: 'left'
          },
          series: [
            {
              type: 'pie',
              radius: '60%',
              data: data.map(([name, value]) => ({ name, value: value * 100 })),
              emphasis: {
                itemStyle: {
                  shadowBlur: 10,
                  shadowOffsetX: 0,
                  shadowColor: 'rgba(0, 0, 0, 0.5)'
                }
              },
              label: {
                formatter: function(params) {
                    return params.name + ': ' + params.value.toFixed(2) + '%'
                }
            }
            }
          ]
        })
        
        window.addEventListener('resize', () => {
          contractChart.resize()
        })
      } catch (error) {
        console.error('Error initializing contract chart:', error)
      }
    }
  }
}
</script>

<style scoped>
.data-management-container {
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

.data-content {
  padding: 20px;
  overflow-y: auto;
}

.card-header {
  display: flex;
  align-items: center;
  gap: 8px;
}

.stats-container {
  padding: 20px;
}

.stat-item {
  background-color: #f5f7fa;
  padding: 20px;
  border-radius: 8px;
  text-align: center;
}

.stat-label {
  font-size: 14px;
  color: #666;
  margin-bottom: 10px;
}

.stat-value {
  font-size: 24px;
  font-weight: bold;
}

.danger {
  color: #f56c6c;
}

.chart {
  width: 100%;
  height: 300px;
}
</style>
