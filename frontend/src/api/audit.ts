// frontend/src/api/audit.ts —— 审计日志：高危操作留痕（容器管理等），仅系统管理员可查。
import http from './http'

export interface AuditLogItem {
  id: number
  operator_id: number | null
  operator_name: string
  action: string
  target_user_id: string | null
  detail: string | null
  created_at: string
}

export interface AuditLogList {
  items: AuditLogItem[]
  total: number
  page: number
  page_size: number
}

export interface AuditLogQuery {
  page?: number
  page_size?: number
  action?: string
  operator?: string
  target_user_id?: string
  start?: string
  end?: string
}

export function listAuditLogs(params: AuditLogQuery) {
  return http.get<AuditLogList>('/audit-logs', { params }).then((r) => r.data)
}
