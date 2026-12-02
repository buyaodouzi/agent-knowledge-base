// src/main.ts —— 前端应用入口：创建 Vue 实例，挂载 Pinia、Router 与 Element Plus，渲染根组件 App.vue。
import { createApp } from 'vue'
import { createPinia } from 'pinia'
import ElementPlus from 'element-plus'
import 'element-plus/dist/index.css'
import App from './App.vue'
import router from './router'
import './styles/index.css'

createApp(App).use(createPinia()).use(router).use(ElementPlus).mount('#app')
