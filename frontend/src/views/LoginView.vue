<!-- LoginView.vue —— 登录页：用户名 + 密码 → JWT。 -->
<template>
  <div class="login-page">
    <div class="login-card">
      <h2 class="login-title">管理后台</h2>
      <p class="login-subtitle">用户 / 权限 / Skill / MCP / 插件 / RAG 文档管理</p>
      <el-input
        v-model="username"
        placeholder="用户名"
        size="large"
        class="login-field"
        @keyup.enter="onLogin"
      />
      <el-input
        v-model="password"
        type="password"
        placeholder="密码"
        size="large"
        class="login-field"
        show-password
        @keyup.enter="onLogin"
      />
      <el-button
        type="primary"
        size="large"
        class="login-btn"
        :loading="loading"
        @click="onLogin"
      >
        登录
      </el-button>
      <p class="login-hint">默认账号：admin / admin123</p>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'

import { login } from '@/api/auth'
import { useAuthStore } from '@/stores/auth'

const router = useRouter()
const auth = useAuthStore()

const username = ref('')
const password = ref('')
const loading = ref(false)

async function onLogin() {
  if (!username.value.trim() || !password.value) {
    ElMessage.warning('请输入用户名和密码')
    return
  }
  loading.value = true
  try {
    const result = await login(username.value.trim(), password.value)
    auth.setAuth(result.access_token, result.username)
    ElMessage.success('登录成功')
    router.push('/users')
  } catch {
    // 错误已由拦截器提示
  } finally {
    loading.value = false
  }
}
</script>

<style scoped>
.login-page {
  display: flex;
  align-items: center;
  justify-content: center;
  height: 100vh;
  background: #1f2d3d;
}
.login-card {
  width: 380px;
  padding: 40px 32px;
  background: #fff;
  border-radius: 8px;
  box-shadow: 0 8px 24px rgba(0, 0, 0, 0.2);
  display: flex;
  flex-direction: column;
}
.login-title {
  margin: 0 0 4px;
  text-align: center;
  font-size: 22px;
}
.login-subtitle {
  margin: 0 0 24px;
  text-align: center;
  font-size: 13px;
  color: #909399;
}
.login-field {
  margin-bottom: 14px;
}
.login-btn {
  margin-top: 6px;
}
.login-hint {
  margin: 16px 0 0;
  text-align: center;
  font-size: 12px;
  color: #c0c4cc;
}
</style>
