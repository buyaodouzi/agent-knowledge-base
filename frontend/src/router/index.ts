// src/router/index.ts —— 管理后台路由表：6 个功能页面，组件按需懒加载。
import { createRouter, createWebHistory } from 'vue-router'

const routes = [
  { path: '/', redirect: '/users' },
  {
    path: '/users',
    name: 'users',
    component: () => import('@/views/UserManageView.vue'),
    meta: { title: '人员管理' },
  },
  {
    path: '/permissions',
    name: 'permissions',
    component: () => import('@/views/PermissionView.vue'),
    meta: { title: '权限设置' },
  },
  {
    path: '/skills',
    name: 'skills',
    component: () => import('@/views/SkillManageView.vue'),
    meta: { title: 'Skill 管理' },
  },
  {
    path: '/mcps',
    name: 'mcps',
    component: () => import('@/views/McpManageView.vue'),
    meta: { title: 'MCP 管理' },
  },
  {
    path: '/plugins',
    name: 'plugins',
    component: () => import('@/views/PluginManageView.vue'),
    meta: { title: '插件管理' },
  },
  {
    path: '/documents',
    name: 'documents',
    component: () => import('@/views/RagDocView.vue'),
    meta: { title: 'RAG 文档管理' },
  },
]

export default createRouter({
  history: createWebHistory(),
  routes,
})
