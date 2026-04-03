<template>
  <div class="skeleton-container">
    <!-- 骨架屏头部 -->
    <div class="skeleton-header">
      <div class="skeleton-logo"></div>
      <div class="skeleton-user"></div>
    </div>
    
    <!-- 骨架屏侧边栏 -->
    <div class="skeleton-sidebar">
      <div v-for="i in 6" :key="i" class="skeleton-menu-item"></div>
    </div>
    
    <!-- 骨架屏主内容 -->
    <div class="skeleton-content">
      <!-- 刷新按钮骨架 -->
      <div class="skeleton-refresh"></div>
      
      <!-- 关键指标卡片骨架 -->
      <div class="skeleton-stats">
        <div v-for="i in 4" :key="i" class="skeleton-stat-card">
          <div class="skeleton-stat-header"></div>
          <div class="skeleton-stat-value"></div>
          <div class="skeleton-stat-change"></div>
        </div>
      </div>
      
      <!-- 图表卡片骨架 -->
      <div class="skeleton-charts">
        <div v-for="i in 7" :key="i" class="skeleton-chart-card">
          <div class="skeleton-chart-header"></div>
          <div class="skeleton-chart-content"></div>
        </div>
      </div>
    </div>
  </div>
</template>

<script>
export default {
  name: 'Skeleton'
}
</script>

<style scoped>
.skeleton-container {
  height: 100vh;
  display: flex;
  flex-direction: column;
  background: #f5f7fa;
}

.skeleton-header {
  background-color: #fff;
  box-shadow: 0 2px 4px rgba(0, 0, 0, 0.1);
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 0 20px;
  height: 60px;
  margin-bottom: 0;
}

.skeleton-logo {
  width: 200px;
  height: 24px;
  background: linear-gradient(90deg, #f0f0f0 25%, #e0e0e0 50%, #f0f0f0 75%);
  background-size: 200% 100%;
  animation: skeleton-loading 1.5s infinite;
  border-radius: 4px;
}

.skeleton-user {
  width: 80px;
  height: 24px;
  background: linear-gradient(90deg, #f0f0f0 25%, #e0e0e0 50%, #f0f0f0 75%);
  background-size: 200% 100%;
  animation: skeleton-loading 1.5s infinite;
  border-radius: 4px;
}

.skeleton-sidebar {
  width: 200px;
  background: #fff;
  padding: 20px 0;
  height: calc(100vh - 60px);
  position: absolute;
  left: 0;
  top: 60px;
  border-right: 1px solid #e4e7ed;
}

.skeleton-menu-item {
  width: 160px;
  height: 40px;
  margin: 0 20px 12px;
  background: linear-gradient(90deg, #f0f0f0 25%, #e0e0e0 50%, #f0f0f0 75%);
  background-size: 200% 100%;
  animation: skeleton-loading 1.5s infinite;
  border-radius: 4px;
}

.skeleton-content {
  margin-left: 200px;
  padding: 20px;
  height: calc(100vh - 60px);
  overflow-y: auto;
}

.skeleton-refresh {
  width: 100px;
  height: 32px;
  margin-bottom: 20px;
  float: right;
  background: linear-gradient(90deg, #f0f0f0 25%, #e0e0e0 50%, #f0f0f0 75%);
  background-size: 200% 100%;
  animation: skeleton-loading 1.5s infinite;
  border-radius: 4px;
}

.skeleton-stats {
  display: flex;
  gap: 20px;
  margin-bottom: 20px;
  clear: both;
}

.skeleton-stat-card {
  flex: 1;
  background: #fff;
  padding: 16px;
  border-radius: 4px;
  box-shadow: 0 2px 4px rgba(0, 0, 0, 0.1);
  height: 150px;
}

.skeleton-stat-header {
  width: 120px;
  height: 20px;
  margin-bottom: 16px;
  background: linear-gradient(90deg, #f0f0f0 25%, #e0e0e0 50%, #f0f0f0 75%);
  background-size: 200% 100%;
  animation: skeleton-loading 1.5s infinite;
  border-radius: 4px;
}

.skeleton-stat-value {
  width: 80px;
  height: 28px;
  margin-bottom: 8px;
  background: linear-gradient(90deg, #f0f0f0 25%, #e0e0e0 50%, #f0f0f0 75%);
  background-size: 200% 100%;
  animation: skeleton-loading 1.5s infinite;
  border-radius: 4px;
}

.skeleton-stat-change {
  width: 60px;
  height: 16px;
  background: linear-gradient(90deg, #f0f0f0 25%, #e0e0e0 50%, #f0f0f0 75%);
  background-size: 200% 100%;
  animation: skeleton-loading 1.5s infinite;
  border-radius: 4px;
}

.skeleton-charts {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: 20px;
}

.skeleton-chart-card {
  background: #fff;
  padding: 16px;
  border-radius: 4px;
  box-shadow: 0 2px 4px rgba(0, 0, 0, 0.1);
  height: 350px;
}

.skeleton-chart-card:nth-last-child(1) {
  grid-column: 1 / -1;
  height: 450px;
}

.skeleton-chart-header {
  width: 150px;
  height: 20px;
  margin-bottom: 16px;
  background: linear-gradient(90deg, #f0f0f0 25%, #e0e0e0 50%, #f0f0f0 75%);
  background-size: 200% 100%;
  animation: skeleton-loading 1.5s infinite;
  border-radius: 4px;
}

.skeleton-chart-content {
  width: 100%;
  height: calc(100% - 40px);
  background: linear-gradient(90deg, #f0f0f0 25%, #e0e0e0 50%, #f0f0f0 75%);
  background-size: 200% 100%;
  animation: skeleton-loading 1.5s infinite;
  border-radius: 4px;
}

@keyframes skeleton-loading {
  0% {
    background-position: 200% 0;
  }
  100% {
    background-position: -200% 0;
  }
}
</style>