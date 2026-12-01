// frontend/src/api/http.ts —— axios 实例：统一 baseURL、超时、错误处理。
import axios from 'axios'
import { ElMessage } from 'element-plus'

const http = axios.create({
  baseURL: '/api/v1',
  timeout: 30000,
})

http.interceptors.response.use(
  (response) => response,
  (error) => {
    const detail = error.response?.data?.detail
    ElMessage.error(detail ?? '请求失败，请稍后重试')
    return Promise.reject(error)
  },
)

export default http
