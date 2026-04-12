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
              <el-dropdown-item @click="$router.push('/dashboard/profile')">个人资料</el-dropdown-item>
              <el-dropdown-item @click="handleLogout">退出登录</el-dropdown-item>
            </el-dropdown-menu>
          </template>
        </el-dropdown>
      </div>
    </el-header>
    <el-container>
      <el-aside width="200px">
        <el-menu :default-active="activeMenu" class="sidebar-menu" @select="handleMenuSelect">
          <el-menu-item index="dashboard">
            <el-icon><House /></el-icon>
            <span>首页</span>
          </el-menu-item>
          <el-menu-item index="prediction">
            <el-icon><DataAnalysis /></el-icon>
            <span>模型预测</span>
          </el-menu-item>
          <el-menu-item index="model-comparison">
            <el-icon><DataLine /></el-icon>
            <span>模型对比</span>
          </el-menu-item>
          <el-menu-item index="model-training">
            <el-icon><MagicStick /></el-icon>
            <span>模型训练</span>
          </el-menu-item>
          <el-menu-item index="intervention">
            <el-icon><MagicStick /></el-icon>
            <span>干预分析</span>
          </el-menu-item>
          <el-menu-item index="data">
            <el-icon><Collection /></el-icon>
            <span>数据管理</span>
          </el-menu-item>
          <el-menu-item index="users" v-if="user.role === 'admin'">
            <el-icon><UserFilled /></el-icon>
            <span>用户管理</span>
          </el-menu-item>
          <el-menu-item index="profile">
            <el-icon><User /></el-icon>
            <span>个人资料</span>
          </el-menu-item>
        </el-menu>
      </el-aside>
      <el-main>
        <router-view />
      </el-main>
    </el-container>
  </div>
</template>

<script>
export default {
  name: 'Dashboard',
  data() {
    return {
      activeMenu: 'dashboard',
      user: {
        username: '',
        role: ''
      }
    }
  },
  mounted() {
    this.loadUserInfo()
    this.setActiveMenu()
  },
  watch: {
    '$route'() {
      this.setActiveMenu()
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
    setActiveMenu() {
      const path = this.$route.path
      if (path === '/dashboard') {
        this.activeMenu = 'dashboard'
      } else if (path.includes('/dashboard/prediction')) {
        this.activeMenu = 'prediction'
      } else if (path.includes('/dashboard/model-comparison')) {
        this.activeMenu = 'model-comparison'
      } else if (path.includes('/dashboard/model-training')) {
        this.activeMenu = 'model-training'
      } else if (path.includes('/dashboard/intervention')) {
        this.activeMenu = 'intervention'
      } else if (path.includes('/dashboard/data')) {
        this.activeMenu = 'data'
      } else if (path.includes('/dashboard/users')) {
        this.activeMenu = 'users'
      } else if (path.includes('/dashboard/profile')) {
        this.activeMenu = 'profile'
      }
    },
    handleMenuSelect(key) {
      switch (key) {
        case 'dashboard':
          this.$router.push('/dashboard')
          break
        case 'prediction':
          this.$router.push('/dashboard/prediction')
          break
        case 'model-comparison':
          this.$router.push('/dashboard/model-comparison')
          break
        case 'model-training':
          this.$router.push('/dashboard/model-training')
          break
        case 'intervention':
          this.$router.push('/dashboard/intervention')
          break
        case 'data':
          this.$router.push('/dashboard/data')
          break
        case 'users':
          this.$router.push('/dashboard/users')
          break
        case 'profile':
          this.$router.push('/dashboard/profile')
          break
      }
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

.el-main {
  padding: 20px;
  overflow-y: auto;
}
</style>