<template>
  <div class="user-management-container">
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
          <el-menu-item index="data" @click="$router.push('/data')">
            <el-icon><Collection /></el-icon>
            <span>数据管理</span>
          </el-menu-item>
          <el-menu-item index="users">
            <el-icon><UserFilled /></el-icon>
            <span>用户管理</span>
          </el-menu-item>
        </el-menu>
      </el-aside>
      <el-main>
        <div class="user-content">
          <el-card>
            <template #header>
              <div class="card-header">
                <el-icon><UserFilled /></el-icon>
                <span>用户管理</span>
              </div>
            </template>
            <el-button type="primary" @click="openAddUserDialog" style="margin-bottom: 20px;">
              添加用户
            </el-button>
            <el-table :data="users" style="width: 100%">
              <el-table-column prop="id" label="ID"></el-table-column>
              <el-table-column prop="username" label="用户名"></el-table-column>
              <el-table-column prop="email" label="邮箱"></el-table-column>
              <el-table-column prop="role" label="角色">
                <template #default="scope">
                  <el-tag :type="scope.row.role === 'admin' ? 'danger' : scope.row.role === 'analyst' ? 'warning' : 'success'">
                    {{ scope.row.role === 'admin' ? '系统管理员' : scope.row.role === 'analyst' ? '分析师' : '普通用户' }}
                  </el-tag>
                </template>
              </el-table-column>
              <el-table-column prop="department" label="部门"></el-table-column>
              <el-table-column prop="created_at" label="创建时间"></el-table-column>
              <el-table-column prop="is_active" label="状态">
                <template #default="scope">
                  <el-switch v-model="scope.row.is_active" @change="updateUserStatus(scope.row)"></el-switch>
                </template>
              </el-table-column>
              <el-table-column label="操作">
                <template #default="scope">
                  <el-button size="small" @click="openEditUserDialog(scope.row)">编辑</el-button>
                  <el-button size="small" type="danger" @click="deleteUser(scope.row.id)">删除</el-button>
                </template>
              </el-table-column>
            </el-table>
          </el-card>
        </div>
      </el-main>
    </el-container>
    <!-- 添加用户对话框 -->
    <el-dialog v-model="addDialogVisible" title="添加用户">
      <el-form :model="addForm" :rules="rules" ref="addForm" label-width="100px">
        <el-form-item label="用户名" prop="username">
          <el-input v-model="addForm.username"></el-input>
        </el-form-item>
        <el-form-item label="邮箱" prop="email">
          <el-input v-model="addForm.email"></el-input>
        </el-form-item>
        <el-form-item label="密码" prop="password">
          <el-input v-model="addForm.password" type="password"></el-input>
        </el-form-item>
        <el-form-item label="角色" prop="role">
          <el-select v-model="addForm.role">
            <el-option label="系统管理员" value="admin"></el-option>
            <el-option label="分析师" value="analyst"></el-option>
            <el-option label="普通用户" value="user"></el-option>
          </el-select>
        </el-form-item>
        <el-form-item label="部门" prop="department">
          <el-input v-model="addForm.department"></el-input>
        </el-form-item>
        <el-form-item label="电话" prop="phone">
          <el-input v-model="addForm.phone"></el-input>
        </el-form-item>
      </el-form>
      <template #footer>
        <span class="dialog-footer">
          <el-button @click="addDialogVisible = false">取消</el-button>
          <el-button type="primary" @click="addUser">确定</el-button>
        </span>
      </template>
    </el-dialog>
    <!-- 编辑用户对话框 -->
    <el-dialog v-model="editDialogVisible" title="编辑用户">
      <el-form :model="editForm" :rules="rules" ref="editForm" label-width="100px">
        <el-form-item label="用户名" prop="username">
          <el-input v-model="editForm.username" disabled></el-input>
        </el-form-item>
        <el-form-item label="邮箱" prop="email">
          <el-input v-model="editForm.email"></el-input>
        </el-form-item>
        <el-form-item label="密码" prop="password">
          <el-input v-model="editForm.password" type="password" placeholder="留空则不修改密码"></el-input>
        </el-form-item>
        <el-form-item label="角色" prop="role">
          <el-select v-model="editForm.role">
            <el-option label="系统管理员" value="admin"></el-option>
            <el-option label="分析师" value="analyst"></el-option>
            <el-option label="普通用户" value="user"></el-option>
          </el-select>
        </el-form-item>
        <el-form-item label="部门" prop="department">
          <el-input v-model="editForm.department"></el-input>
        </el-form-item>
        <el-form-item label="电话" prop="phone">
          <el-input v-model="editForm.phone"></el-input>
        </el-form-item>
      </el-form>
      <template #footer>
        <span class="dialog-footer">
          <el-button @click="editDialogVisible = false">取消</el-button>
          <el-button type="primary" @click="updateUser">确定</el-button>
        </span>
      </template>
    </el-dialog>
  </div>
</template>

<script>
import axios from 'axios'

export default {
  name: 'UserManagement',
  data() {
    return {
      activeMenu: 'users',
      user: {
        username: '',
        role: ''
      },
      users: [
        { id: 1, username: 'admin', email: 'admin@example.com', role: 'admin', department: 'IT', phone: '13800138000', created_at: '2026-03-29 10:00:00', is_active: true },
        { id: 2, username: 'analyst1', email: 'analyst1@example.com', role: 'analyst', department: '数据分析', phone: '13900139000', created_at: '2026-03-29 10:30:00', is_active: true },
        { id: 3, username: 'user1', email: 'user1@example.com', role: 'user', department: '市场部', phone: '13700137000', created_at: '2026-03-29 11:00:00', is_active: true }
      ],
      addDialogVisible: false,
      editDialogVisible: false,
      addForm: {
        username: '',
        email: '',
        password: '',
        role: 'user',
        department: '',
        phone: ''
      },
      editForm: {
        id: '',
        username: '',
        email: '',
        password: '',
        role: '',
        department: '',
        phone: ''
      },
      rules: {
        username: [
          { required: true, message: '请输入用户名', trigger: 'blur' }
        ],
        email: [
          { required: true, message: '请输入邮箱', trigger: 'blur' },
          { type: 'email', message: '请输入正确的邮箱格式', trigger: 'blur' }
        ],
        password: [
          { required: true, message: '请输入密码', trigger: 'blur' },
          { min: 6, message: '密码长度不能少于6位', trigger: 'blur' }
        ],
        role: [
          { required: true, message: '请选择角色', trigger: 'blur' }
        ]
      }
    }
  },
  mounted() {
    // 从localStorage读取用户信息
    this.loadUserInfo()
  },
  methods: {
    loadUserInfo() {
      const userStr = localStorage.getItem('user')
      if (userStr) {
        try {
          const userData = JSON.parse(userStr)
          this.user.username = userData.username || '未知用户'
          this.user.role = userData.role || 'user'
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
    openAddUserDialog() {
      this.addForm = {
        username: '',
        email: '',
        password: '',
        role: 'user',
        department: '',
        phone: ''
      }
      this.addDialogVisible = true
    },
    openEditUserDialog(user) {
      this.editForm = {
        id: user.id,
        username: user.username,
        email: user.email,
        password: '',
        role: user.role,
        department: user.department,
        phone: user.phone
      }
      this.editDialogVisible = true
    },
    addUser() {
      this.$refs.addForm.validate((valid) => {
        if (valid) {
          // 添加新用户
          const newUser = {
            id: this.users.length + 1,
            username: this.addForm.username,
            email: this.addForm.email,
            role: this.addForm.role,
            department: this.addForm.department,
            phone: this.addForm.phone,
            created_at: new Date().toLocaleString(),
            is_active: true
          }
          this.users.push(newUser)
          this.$message.success('用户添加成功')
          this.addDialogVisible = false
        }
      })
    },
    updateUser() {
      this.$refs.editForm.validate((valid) => {
        if (valid) {
          // 更新用户信息
          const index = this.users.findIndex(user => user.id === this.editForm.id)
          if (index !== -1) {
            this.users[index] = {
              ...this.users[index],
              email: this.editForm.email,
              role: this.editForm.role,
              department: this.editForm.department,
              phone: this.editForm.phone
            }
            this.$message.success('用户更新成功')
            this.editDialogVisible = false
          }
        }
      })
    },
    deleteUser(id) {
      this.$confirm('确定要删除这个用户吗？', '提示', {
        confirmButtonText: '确定',
        cancelButtonText: '取消',
        type: 'warning'
      }).then(() => {
        // 删除用户
        this.users = this.users.filter(user => user.id !== id)
        this.$message.success('删除成功')
      }).catch(() => {
        this.$message.info('已取消删除')
      })
    },
    updateUserStatus(user) {
      // 更新用户状态
      const index = this.users.findIndex(u => u.id === user.id)
      if (index !== -1) {
        this.users[index].is_active = user.is_active
        this.$message.success('用户状态更新成功')
      }
    }
  }
}
</script>

<style scoped>
.user-management-container {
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

.user-content {
  padding: 20px;
  overflow-y: auto;
}

.card-header {
  display: flex;
  align-items: center;
  gap: 8px;
}

.dialog-footer {
  text-align: right;
}
</style>
