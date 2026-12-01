// stores/auth.ts —— 登录态：token 与用户名，持久化到 localStorage。
import { defineStore } from 'pinia'
import { ref } from 'vue'

const TOKEN_KEY = 'kb_admin_token'
const USER_KEY = 'kb_admin_user'

export const useAuthStore = defineStore('auth', () => {
  const token = ref(localStorage.getItem(TOKEN_KEY) || '')
  const username = ref(localStorage.getItem(USER_KEY) || '')

  function setAuth(newToken: string, newUsername: string) {
    token.value = newToken
    username.value = newUsername
    localStorage.setItem(TOKEN_KEY, newToken)
    localStorage.setItem(USER_KEY, newUsername)
  }

  function clearAuth() {
    token.value = ''
    username.value = ''
    localStorage.removeItem(TOKEN_KEY)
    localStorage.removeItem(USER_KEY)
  }

  return { token, username, setAuth, clearAuth }
})
