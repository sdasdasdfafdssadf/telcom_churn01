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
          <el-menu-item index="model-comparison" @click="$router.push('/model-comparison')">
            <el-icon><DataLine /></el-icon>
            <span>模型对比</span>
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
                  :file-list="fileList"
                  :limit="1"
                  accept=".csv,.parquet"
                >
                  <el-button type="primary">选择文件</el-button>
                  <template #tip>
                    <div class="el-upload__tip">
                      请上传CSV或Parquet格式的数据文件
                    </div>
                  </template>
                </el-upload>
                <el-button type="primary" @click="handleUpload" style="margin-top: 10px;" :disabled="fileList.length === 0">上传数据</el-button>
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
                        :page-sizes="[2, 5, 10, 20]"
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
        username: '',
        role: ''
      },
      datasets: [],
      fileList: [],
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
      pageSize: 2,
      totalItems: 0
    }
  },
  mounted() {
    // 从localStorage读取用户信息
    this.loadUserInfo()
    // 获取数据列表
    this.fetchDatasets()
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
  computed: {
    paginatedDatasetContent() {
      const start = (this.currentPage - 1) * this.pageSize
      const end = start + this.pageSize
      return this.datasetContent.slice(start, end)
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
    handleFileChange(file, fileList) {
      console.log('文件选择:', file)
      this.fileList = fileList
    },
    handleUpload() {
      if (this.fileList.length === 0) {
        this.$message.error('请先选择文件')
        return
      }
      
      const file = this.fileList[0].raw
      const formData = new FormData()
      formData.append('file', file)
      
      // 显示加载提示
      const loadingMessage = this.$message({
        message: '正在上传数据，请稍候...',
        type: 'info',
        duration: 0,
        showClose: true
      })
      
      // 调用后端API上传文件
      axios.post('http://localhost:8000/api/data/upload/', formData, {
        headers: {
          'Content-Type': 'multipart/form-data'
        },
        withCredentials: true // 携带cookie，使用session认证
      })
        .then(response => {
          loadingMessage.close()
          if (response.data.status === 'success') {
            this.$message.success('数据上传成功')
            // 清空文件列表
            this.fileList = []
            // 刷新数据列表
            this.fetchDatasets()
          } else {
            this.$message.error(response.data.message)
          }
        })
        .catch(error => {
          loadingMessage.close()
          console.error('上传失败:', error)
          this.$message.error('上传失败，请重试')
        })
    },
    fetchDatasets() {
      // 从后端API获取数据列表
      axios.get('http://localhost:8000/api/data/list/', {
        withCredentials: true // 携带cookie，使用session认证
      })
        .then(response => {
          if (response.data.status === 'success') {
            this.datasets = response.data.datasets
            this.totalItems = this.datasets.length
          } else {
            this.$message.error(response.data.message)
          }
        })
        .catch(error => {
          console.error('获取数据列表失败:', error)
          this.$message.error('获取数据列表失败，请重试')
        })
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
        // 调用后端API删除数据
        axios.post(`http://localhost:8000/api/data/delete/`, { file_id: id }, {
          withCredentials: true // 携带cookie，使用session认证
        })
          .then(response => {
            if (response.data.status === 'success') {
              this.$message.success('删除成功')
              // 刷新数据列表
              this.fetchDatasets()
            } else {
              this.$message.error(response.data.message)
            }
          })
          .catch(error => {
            console.error('删除失败:', error)
            this.$message.error('删除失败，请重试')
          })
      }).catch(() => {
        this.$message.info('已取消删除')
      })
    },
    viewData(dataset) {
      this.selectedDataset = dataset
      this.currentPage = 1
      this.pageSize = 2
      // 模拟获取数据内容，实际项目中应该调用后端API
      this.getDatasetContent()
    },
    getDatasetContent() {
      // 从后端API获取数据内容
      if (!this.selectedDataset) return
      
      // 显示加载提示
      const loadingMessage = this.$message({
        message: '正在加载数据内容，请稍候...',
        type: 'info',
        duration: 0,
        showClose: true
      })
      
      axios.post('http://localhost:8000/api/data/content/', {
        file_id: this.selectedDataset.id,
        page: this.currentPage,
        page_size: this.pageSize
      }, {
        withCredentials: true // 携带cookie，使用session认证
      })
        .then(response => {
          loadingMessage.close()
          if (response.data.status === 'success') {
            this.datasetContent = response.data.data
            this.totalItems = response.data.total
          } else {
            this.$message.error(response.data.message)
            this.datasetContent = []
            this.totalItems = 0
          }
        })
        .catch(error => {
          loadingMessage.close()
          console.error('获取数据内容失败:', error)
          this.$message.error('获取数据内容失败，请重试')
          this.datasetContent = []
          this.totalItems = 0
        })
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