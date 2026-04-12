import { createRouter, createWebHistory } from 'vue-router'
import Login from '../views/Login.vue'
import Register from '../views/Register.vue'
import Dashboard from '../views/Dashboard.vue'
import Prediction from '../views/Prediction.vue'
import ModelComparison from '../views/ModelComparison.vue'
import ModelTraining from '../views/ModelTraining.vue'
import Intervention from '../views/Intervention.vue'
import DataManagement from '../views/DataManagement.vue'
import UserManagement from '../views/UserManagement.vue'
import Profile from '../views/Profile.vue'

const routes = [
  {
    path: '/',
    redirect: '/login'
  },
  {
    path: '/login',
    name: 'Login',
    component: Login
  },
  {
    path: '/register',
    name: 'Register',
    component: Register
  },
  {
    path: '/dashboard',
    name: 'Dashboard',
    component: Dashboard,
    children: [
      {
        path: '',
        name: 'Home',
        component: () => import('../components/DashboardHome.vue')
      },
      {
        path: 'prediction',
        name: 'Prediction',
        component: Prediction
      },
      {
        path: 'model-comparison',
        name: 'ModelComparison',
        component: ModelComparison
      },
      {
        path: 'model-training',
        name: 'ModelTraining',
        component: ModelTraining
      },
      {
        path: 'intervention',
        name: 'Intervention',
        component: Intervention
      },
      {
        path: 'data',
        name: 'DataManagement',
        component: DataManagement
      },
      {
        path: 'users',
        name: 'UserManagement',
        component: UserManagement
      },
      {
        path: 'profile',
        name: 'Profile',
        component: Profile
      }
    ]
  }
]

const router = createRouter({
  history: createWebHistory(),
  routes
})

// 路由守卫
router.beforeEach((to, from, next) => {
  const user = localStorage.getItem('user')
  if (to.path !== '/login' && to.path !== '/register' && !user) {
    next('/login')
  } else {
    next()
  }
})

export default router
