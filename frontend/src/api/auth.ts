// api/auth.ts —— 登录接口。
import http from './http'

export interface LoginResult {
  access_token: string
  token_type: string
  user_id: number
  username: string
}

export function login(username: string, password: string) {
  return http
    .post<LoginResult>('/auth/login', { username, password })
    .then((r) => r.data)
}
