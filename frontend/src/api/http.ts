// frontend/src/api/http.ts —— axios 实例：统一 baseURL、超时、token 注入、错误处理。
import axios from 'axios'
import { ElMessage } from 'element-plus'

const TOKEN_KEY = 'kb_admin_token'

const http = axios.create({
  baseURL: '/api/v1',
  timeout: 30000,
})

// 请求拦截器：自动携带登录 token
http.interceptors.request.use((config) => {
  const token = localStorage.getItem(TOKEN_KEY)
  if (token) {
    config.headers.Authorization = `Bearer ${token}`
  }
  return config
})

// 响应拦截器：统一错误提示 + 401 处理
http.interceptors.response.use(
  (response) => response,
  (error) => {
    const status = error.response?.status
    const detail = error.response?.data?.detail
    const url = String(error.config?.url ?? '')
    // 登录接口的 401 是「账号密码错误」，要展示服务端原因；其他 401 才是会话过期
    const isLoginRequest = url.includes('/auth/login')

    if (status === 401 && !isLoginRequest) {
      localStorage.removeItem(TOKEN_KEY)
      localStorage.removeItem('kb_admin_user')
      ElMessage.error('登录已过期，请重新登录')
      window.location.href = '/login'
    } else {
      ElMessage.error(detail ?? '请求失败，请稍后重试')
    }
    return Promise.reject(error)
  },
)

export default http
