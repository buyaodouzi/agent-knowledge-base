// src/main.ts —— 前端应用入口：创建 Vue 实例，挂载 Pinia 与 Router，渲染根组件 App.vue。
import { createApp } from 'vue'
import { createPinia } from 'pinia'
import App from './App.vue'
import router from './router'

createApp(App).use(createPinia()).use(router).mount('#app')