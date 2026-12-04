<!-- App.vue —— 管理后台根组件：左右布局（左侧功能栏 + 右侧内容展示区）。 -->
<template>
  <div class="admin-shell">
    <!-- 左侧功能栏 -->
    <aside class="sidebar">
      <div class="logo">管理后台</div>
      <nav class="menu">
        <div
          v-for="item in menuItems"
          :key="item.path"
          class="menu-item"
          :class="{ active: isActive(item.path) }"
          @click="navigate(item.path)"
        >
          <el-icon class="menu-icon"><component :is="item.icon" /></el-icon>
          <span class="menu-text">{{ item.label }}</span>
        </div>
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
import { type Component } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import {
  Avatar,
  Collection,
  Coin,
  Connection,
  Cpu,
  Folder,
  Lock,
  MagicStick,
  Tools,
  User,
} from '@element-plus/icons-vue'

import { useAuthStore } from '@/stores/auth'

const auth = useAuthStore()

interface MenuItem {
  label: string
  path: string
  icon: Component
}

const menuItems: MenuItem[] = [
  { label: '用户管理', path: '/users', icon: User },
  { label: '权限管理', path: '/permissions', icon: Lock },
  { label: 'Skill 管理', path: '/skills', icon: MagicStick },
  { label: 'MCP 管理', path: '/mcps', icon: Connection },
  { label: 'RAG 文档管理', path: '/documents', icon: Collection },
  { label: '知识库管理', path: '/knowledge-bases', icon: Folder },
  { label: '模型管理', path: '/llm', icon: Cpu },
  { label: '工具管理', path: '/tools', icon: Tools },
  { label: 'Agent 管理', path: '/agents', icon: Avatar },
  { label: '额度管理', path: '/quota', icon: Coin },
]

const route = useRoute()
const router = useRouter()

function isActive(path: string) {
  return route.path === path || route.path.startsWith(path + '/')
}

function navigate(path: string) {
  if (route.path !== path) router.push(path)
}

function onLogout() {
  auth.clearAuth()
  ElMessage.success('已退出登录')
  router.push('/login')
}
</script>

<style scoped>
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
  background: #1f2d3d;
  color: #fff;
}
.logo {
  height: 56px;
  display: flex;
  align-items: center;
  padding: 0 20px;
  font-size: 16px;
  font-weight: 700;
  border-bottom: 1px solid rgba(255, 255, 255, 0.1);
  flex-shrink: 0;
}
.menu {
  flex: 1;
  overflow-y: auto;
  padding: 8px 0;
  /* 深色侧栏不显示滚动条 */
  scrollbar-width: none;
  -ms-overflow-style: none;
}
.menu::-webkit-scrollbar {
  width: 0;
}
.menu-item {
  display: flex;
  align-items: center;
  gap: 10px;
  height: 44px;
  padding: 0 20px;
  cursor: pointer;
  color: rgba(255, 255, 255, 0.75);
  transition: background 0.2s, color 0.2s;
}
.menu-item:hover {
  background: rgba(255, 255, 255, 0.08);
  color: #fff;
}
.menu-item.active {
  background: #409eff;
  color: #fff;
}
.menu-icon {
  font-size: 18px;
  flex-shrink: 0;
}
.menu-text {
  font-size: 14px;
}

.sidebar-footer {
  flex-shrink: 0;
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 12px 16px;
  border-top: 1px solid rgba(255, 255, 255, 0.1);
}
.user-name {
  font-size: 13px;
  color: rgba(255, 255, 255, 0.85);
  max-width: 100px;
  overflow: hidden;
  white-space: nowrap;
  text-overflow: ellipsis;
}
.logout-btn {
  color: rgba(255, 255, 255, 0.7);
}

.content {
  flex: 1;
  min-width: 0;
  overflow: auto;
  padding: 20px;
  background: #f5f7fa;
  box-sizing: border-box;
  /* 隐藏纵向滚动条，但保留滚动能力（滚轮 / 触控板仍可滚动） */
  scrollbar-width: none;
  -ms-overflow-style: none;
}
.content::-webkit-scrollbar {
  width: 0;
  height: 0;
}
</style>
