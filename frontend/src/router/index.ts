// src/router/index.ts —— 路由表：知识库管理、对话、文档详情三条路由，组件全部按需懒加载。
// 这是 main.ts 里 import router from './router' 的默认导出，缺少它类型检查会直接失败。
import { createRouter, createWebHistory } from 'vue-router'

const routes = [
  { path: '/', redirect: '/home' },
  {
    path: '/home',
    name: 'home',
    component: () => import('@/views/home.vue'),
  },
  {
    path: '/chat',
    name: 'chat',
    component: () => import('@/views/ChatView.vue'),
  },
  {
    path: '/knowledge',
    name: 'knowledge',
    component: () => import('@/views/KnowledgeBaseView.vue'),
  },
  {
    path: '/documents/:id',
    name: 'document-detail',
    component: () => import('@/views/DocumentDetailView.vue'),
  },
]

export default createRouter({
  history: createWebHistory(),
  routes,
})