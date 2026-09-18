<!-- App.vue —— 前端根组件：承载整体布局（侧边导航 + 路由出口）。 -->
<template>
  <div class="app-shell">
    <router-view />
  </div>
</template>

<script setup lang="ts">
// 根组件暂无逻辑，页面切换由 vue-router 负责。
</script>