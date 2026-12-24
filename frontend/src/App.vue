<!-- App.vue —— 管理后台根组件：左右布局（左侧功能栏 + 右侧内容展示区）。 -->
<template>
  <!-- 登录页：独立页面，不渲染侧栏 -->
  <div v-if="isLoginPage" class="standalone-page">
    <router-view />
  </div>

  <!-- 已登录：左右布局（侧栏 + 内容区） -->
  <div v-else class="admin-shell">
    <!-- 左侧功能栏 -->
    <aside class="sidebar">
      <div class="logo">管理后台</div>
      <nav class="menu">
        <template v-for="item in menuItems" :key="item.label">
          <!-- 有子菜单的父级 -->
          <template v-if="item.children">
            <div class="menu-item" @click="toggleGroup(item.label)">
              <el-icon class="menu-icon"><component :is="item.icon" /></el-icon>
              <span class="menu-text">{{ item.label }}</span>
              <el-icon class="menu-arrow" :class="{ open: openGroups.includes(item.label) }">
                <ArrowDown />
              </el-icon>
            </div>
            <div v-show="openGroups.includes(item.label)" class="sub-menu">
              <div
                v-for="child in item.children"
                :key="child.path"
                class="menu-item sub-item"
                :class="{ active: isActive(child.path) }"
                @click="navigate(child.path)"
              >
                <el-icon class="sub-icon"><component :is="child.icon" /></el-icon>
                <span class="menu-text">{{ child.label }}</span>
              </div>
            </div>
          </template>
          <!-- 叶子菜单 -->
          <div
            v-else
            class="menu-item"
            :class="{ active: isActive(item.path!) }"
            @click="navigate(item.path!)"
          >
            <el-icon class="menu-icon"><component :is="item.icon" /></el-icon>
            <span class="menu-text">{{ item.label }}</span>
          </div>
        </template>
      </nav>
      <div class="sidebar-footer">
        <span class="user-name">{{ auth.username }}</span>
        <el-button text size="small" class="logout-btn" @click="onLogout">
          退出
        </el-button>
      </div>
    </aside>

    <!-- 右侧内容展示区 -->
    <main class="content">
      <router-view />
    </main>
  </div>
</template>

<script setup lang="ts">
import { computed, ref, watch, type Component } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import {
  ArrowDown,
  Avatar,
  Box,
  Coin,
  Connection,
  Cpu,
  DataAnalysis,
  Document,
  DocumentChecked,
  Folder,
  FolderOpened,
  Lock,
  MagicStick,
  Memo,
  Monitor,
  Notebook,
  Odometer,
  Reading,
  Search,
  Setting,
  Share,
  Tools,
  TrendCharts,
  User,
} from '@element-plus/icons-vue'

import { useAuthStore } from '@/stores/auth'

const auth = useAuthStore()

interface SubMenuItem {
  label: string
  path: string
  icon: Component
}
interface MenuItem {
  label: string
  icon: Component
  path?: string
  children?: SubMenuItem[]
}

const menuItems: MenuItem[] = [
  { label: '用户管理', path: '/users', icon: User },
  { label: '权限管理', path: '/permissions', icon: Lock },
  { label: 'Skill 管理', path: '/skills', icon: MagicStick },
  { label: 'MCP 管理', path: '/mcps', icon: Connection },
  {
    label: '知识库管理',
    icon: Folder,
    children: [
      { label: '知识库平台', path: '/knowledge-bases', icon: FolderOpened },
      { label: '资料中心', path: '/documents', icon: Document },
      { label: 'Wiki知识库', path: '/wiki', icon: Reading },
      { label: '知识图谱', path: '/knowledge-graph', icon: Share },
      { label: '检索问答', path: '/retrieve-query', icon: Search },
      { label: '检索策略', path: '/retrieve-config', icon: Setting },
      { label: '评估与优化', path: '/evaluation', icon: DataAnalysis },
    ],
  },
  { label: '模型管理', path: '/llm', icon: Cpu },
  { label: '工具管理', path: '/tools', icon: Tools },
  { label: 'Agent 管理', path: '/agents', icon: Avatar },
  { label: '多 Agent 编排', path: '/orchestrations', icon: Share },
  { label: '额度管理', path: '/quota', icon: Coin },
  { label: '容器管理', path: '/containers', icon: Box },
  { label: '审计日志', path: '/audit-logs', icon: DocumentChecked },
  { label: '小说创作', path: '/novels', icon: Notebook },
  {
    label: '监控中心',
    icon: Monitor,
    children: [
      { label: '监控总览', path: '/monitoring', icon: Odometer },
      { label: '链路追踪', path: '/monitoring/traces', icon: Share },
      { label: '日志查询', path: '/monitoring/logs', icon: Memo },
      { label: '指标监控', path: '/monitoring/metrics', icon: TrendCharts },
    ],
  },
]

const route = useRoute()
const router = useRouter()

// 登录页为独立页面，不渲染侧栏
const isLoginPage = computed(() => route.path === '/login')

const openGroups = ref<string[]>(['知识库管理'])

function isActive(path: string) {
  return route.path === path || route.path.startsWith(path + '/')
}

function navigate(path: string) {
  if (route.path !== path) router.push(path)
}

function toggleGroup(label: string) {
  const i = openGroups.value.indexOf(label)
  if (i >= 0) openGroups.value.splice(i, 1)
  else openGroups.value.push(label)
}

// 路由变化时，自动展开当前子菜单所属的父级
watch(
  () => route.path,
  () => {
    for (const item of menuItems) {
      if (item.children?.some((c) => isActive(c.path))) {
        if (!openGroups.value.includes(item.label)) {
          openGroups.value.push(item.label)
        }
      }
    }
  },
)

function onLogout() {
  auth.clearAuth()
  ElMessage.success('已退出登录')
  router.push('/login')
}
</script>

<style scoped>
.standalone-page {
  height: 100vh;
  width: 100%;
}

.admin-shell {
  display: flex;
  height: 100vh;
  width: 100%;
  overflow: hidden;
}

.sidebar {
  display: flex;
  flex-direction: column;
  flex-shrink: 0;
  width: 200px;
  background: var(--kb-sidebar-bg);
  color: var(--kb-sidebar-text);
}
.logo {
  height: 56px;
  display: flex;
  align-items: center;
  padding: 0 20px;
  font-size: 16px;
  font-weight: 700;
  color: var(--kb-sidebar-text-strong);
  border-bottom: 1px solid var(--kb-sidebar-divider);
  flex-shrink: 0;
}
.menu {
  flex: 1;
  overflow-y: auto;
  padding: 8px 0;
  overscroll-behavior: contain;
}
.menu-item {
  display: flex;
  align-items: center;
  gap: 10px;
  height: 44px;
  padding: 0 20px;
  cursor: pointer;
  color: var(--kb-sidebar-text);
  transition: background 0.2s, color 0.2s;
}
.menu-item:hover {
  background: var(--kb-sidebar-bg-hover);
  color: var(--kb-sidebar-text-active);
}
.menu-item.active {
  background: var(--kb-sidebar-bg-active);
  color: var(--kb-sidebar-text-active);
}
.menu-icon {
  font-size: 18px;
  flex-shrink: 0;
}
.menu-text {
  font-size: 14px;
}
.menu-arrow {
  margin-left: auto;
  font-size: 12px;
  flex-shrink: 0;
  transition: transform 0.2s;
}
.menu-arrow.open {
  transform: rotate(180deg);
}
.sub-menu {
  background: var(--kb-sidebar-sub-bg);
}
.sub-item {
  height: 38px;
  padding-left: 36px;
}
.sub-item .menu-text {
  font-size: 13px;
}
.sub-icon {
  font-size: 15px;
  flex-shrink: 0;
  opacity: 0.85;
}

.sidebar-footer {
  flex-shrink: 0;
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 12px 16px;
  border-top: 1px solid var(--kb-sidebar-divider);
}
.user-name {
  font-size: 13px;
  color: var(--kb-sidebar-text-strong);
  max-width: 100px;
  overflow: hidden;
  white-space: nowrap;
  text-overflow: ellipsis;
}
.logout-btn {
  color: var(--kb-sidebar-text);
}

.content {
  flex: 1;
  min-width: 0;
  overflow: auto;
  padding: 20px;
  background: var(--kb-content-bg);
  box-sizing: border-box;
  overscroll-behavior: contain;
}
</style>
