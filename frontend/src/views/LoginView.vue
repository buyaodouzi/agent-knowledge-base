<!-- LoginView.vue —— 登录页：上下布局（顶部品牌 + 下方登录表单，白色系）。 -->
<template>
  <div class="login-page">
    <div class="login-card">
      <!-- 顶部品牌区 -->
      <div class="login-brand">
        <div class="brand-logo">
          <el-icon><DataAnalysis /></el-icon>
        </div>
        <h1 class="brand-title">AI 知识库管理后台</h1>
        <p class="brand-desc">统一管理用户、权限、模型、知识库与多 Agent 编排</p>
        <ul class="brand-features">
          <li><el-icon><Cpu /></el-icon><span>模型与额度</span></li>
          <li><el-icon><Reading /></el-icon><span>知识库与图谱</span></li>
          <li><el-icon><Share /></el-icon><span>多 Agent 编排</span></li>
        </ul>
      </div>

      <!-- 下方登录表单 -->
      <div class="login-form">
        <el-form @submit.prevent="onLogin">
          <el-form-item>
            <el-input
              v-model="username"
              placeholder="用户名"
              size="large"
              @keyup.enter="onLogin"
            >
              <template #prefix><el-icon><User /></el-icon></template>
            </el-input>
          </el-form-item>
          <el-form-item>
            <el-input
              v-model="password"
              type="password"
              placeholder="密码"
              size="large"
              show-password
              @keyup.enter="onLogin"
            >
              <template #prefix><el-icon><Lock /></el-icon></template>
            </el-input>
          </el-form-item>
          <el-button
            type="primary"
            size="large"
            class="login-btn"
            :loading="loading"
            @click="onLogin"
          >
            登 录
          </el-button>
        </el-form>
        <p class="login-hint">默认账号：admin / admin123</p>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { Cpu, DataAnalysis, Lock, Reading, Share, User } from '@element-plus/icons-vue'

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
  min-height: 100vh;
  padding: 24px;
  box-sizing: border-box;
  background: linear-gradient(
    160deg,
    var(--el-color-primary-light-9) 0%,
    var(--el-bg-color) 45%
  );
}

.login-card {
  width: 400px;
  max-width: 100%;
  padding: 40px 36px 32px;
  box-sizing: border-box;
  background: var(--el-bg-color);
  border: 1px solid var(--el-border-color-lighter);
  border-radius: 12px;
  box-shadow: 0 12px 40px rgba(30, 41, 59, 0.08);
}

/* ---- 顶部品牌区 ---- */
.login-brand {
  text-align: center;
}
.brand-logo {
  width: 56px;
  height: 56px;
  margin: 0 auto 16px;
  border-radius: 14px;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 30px;
  color: #ffffff;
  background: linear-gradient(
    135deg,
    var(--el-color-primary-dark-2) 0%,
    var(--el-color-primary) 100%
  );
}
.brand-title {
  margin: 0 0 8px;
  font-size: 22px;
  font-weight: 700;
  color: var(--el-text-color-primary);
}
.brand-desc {
  margin: 0 0 20px;
  font-size: 13px;
  color: var(--el-text-color-secondary);
}
.brand-features {
  list-style: none;
  margin: 0 0 28px;
  padding: 0;
  display: flex;
  justify-content: center;
  flex-wrap: wrap;
  gap: 8px 18px;
}
.brand-features li {
  display: flex;
  align-items: center;
  gap: 6px;
  font-size: 12px;
  color: var(--el-text-color-secondary);
}
.brand-features .el-icon {
  font-size: 15px;
  color: var(--el-color-primary);
  flex-shrink: 0;
}

/* ---- 下方登录表单 ---- */
.login-form {
  border-top: 1px solid var(--el-border-color-lighter);
  padding-top: 24px;
}
.login-btn {
  width: 100%;
  margin-top: 4px;
}
.login-hint {
  margin: 16px 0 0;
  text-align: center;
  font-size: 12px;
  color: var(--el-text-color-placeholder);
}
</style>
