// src/router/index.ts —— 管理后台路由表：登录页 + 6 个功能页面，组件按需懒加载。
import { createRouter, createWebHistory } from 'vue-router'

const routes = [
  { path: '/', redirect: '/users' },
  {
    path: '/login',
    name: 'login',
    component: () => import('@/views/LoginView.vue'),
    meta: { title: '登录' },
  },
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
    path: '/documents',
    name: 'documents',
    component: () => import('@/views/RagDocView.vue'),
    meta: { title: '资料中心' },
  },
  {
    path: '/knowledge-bases',
    name: 'knowledge-bases',
    component: () => import('@/views/KnowledgeBaseView.vue'),
    meta: { title: '知识库平台' },
  },
  {
    path: '/wiki',
    name: 'wiki',
    component: () => import('@/views/WikiView.vue'),
    meta: { title: 'Wiki知识库' },
  },
  {
    path: '/knowledge-graph',
    name: 'knowledge-graph',
    component: () => import('@/views/KnowledgeGraphView.vue'),
    meta: { title: '知识图谱' },
  },
  {
    path: '/evaluation',
    name: 'evaluation',
    component: () => import('@/views/EvaluationView.vue'),
    meta: { title: '评估与优化' },
  },
  {
    path: '/retrieve-query',
    name: 'retrieve-query',
    component: () => import('@/views/RetrieveQueryView.vue'),
    meta: { title: '检索问答' },
  },
  {
    path: '/retrieve-config',
    name: 'retrieve-config',
    component: () => import('@/views/RetrieveConfigView.vue'),
    meta: { title: '检索策略' },
  },
  {
    path: '/llm',
    name: 'llm',
    component: () => import('@/views/LlmManageView.vue'),
    meta: { title: '模型管理' },
  },
  {
    path: '/tools',
    name: 'tools',
    component: () => import('@/views/ToolManageView.vue'),
    meta: { title: '工具管理' },
  },
  {
    path: '/agents',
    name: 'agents',
    component: () => import('@/views/AgentManageView.vue'),
    meta: { title: 'Agent 管理' },
  },
  {
    path: '/orchestrations',
    name: 'orchestrations',
    component: () => import('@/views/OrchestrationView.vue'),
    meta: { title: '多 Agent 编排' },
  },
  {
    path: '/quota',
    name: 'quota',
    component: () => import('@/views/QuotaManageView.vue'),
    meta: { title: '额度管理' },
  },
  {
    path: '/monitoring',
    name: 'monitoring',
    component: () => import('@/views/MonitoringOverviewView.vue'),
    meta: { title: '监控总览' },
  },
  {
    path: '/monitoring/traces',
    name: 'monitoring-traces',
    component: () => import('@/views/TraceListView.vue'),
    meta: { title: '链路追踪' },
  },
  {
    path: '/monitoring/logs',
    name: 'monitoring-logs',
    component: () => import('@/views/LogQueryView.vue'),
    meta: { title: '日志查询' },
  },
  {
    path: '/monitoring/metrics',
    name: 'monitoring-metrics',
    component: () => import('@/views/MetricsView.vue'),
    meta: { title: '指标监控' },
  },
  {
    path: '/containers',
    name: 'containers',
    component: () => import('@/views/ContainerManageView.vue'),
    meta: { title: '容器管理' },
  },
  {
    path: '/audit-logs',
    name: 'audit-logs',
    component: () => import('@/views/AuditLogView.vue'),
    meta: { title: '审计日志' },
  },
  {
    path: '/novels',
    name: 'novels',
    component: () => import('@/views/NovelManageView.vue'),
    meta: { title: '小说创作' },
  },
  {
    path: '/novels/:id',
    name: 'novel-detail',
    component: () => import('@/views/NovelProjectView.vue'),
    meta: { title: '小说台账' },
  },
]

const router = createRouter({
  history: createWebHistory(),
  routes,
})

// 路由守卫：未登录跳转登录页
router.beforeEach((to) => {
  const token = localStorage.getItem('kb_admin_token')
  if (to.path !== '/login' && !token) {
    return '/login'
  }
  if (to.path === '/login' && token) {
    return '/users'
  }
})

export default router
