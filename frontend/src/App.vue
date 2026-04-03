<template>
  <div id="app">
    <keep-alive :include="cachedViews">
      <router-view />
    </keep-alive>
  </div>
</template>

<script>
export default {
  name: 'App',
  data() {
    return {
      // 需要缓存的组件名称列表
      cachedViews: [
        'Intervention',
        'Dashboard',
        'Prediction',
        'DataManagement',
        'ModelComparison'
      ]
    }
  }
}
</script>

<style>
* {
  margin: 0;
  padding: 0;
  box-sizing: border-box;
}

body {
  font-family: 'Arial', sans-serif;
  background-color: #f5f7fa;
}

#app {
  height: 100vh;
  width: 100%;
}
</style>
