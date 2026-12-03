// frontend/src/api/admin.ts —— 管理后台接口封装（用户/角色/权限/skill/mcp/插件）。
import http from './http'

export interface AdminUser {
  id: number
  username: string
  name: string
  email: string | null
  role_ids: number[]
  is_active: boolean
}

export interface AdminRole {
  id: number
  name: string
  permission_ids: number[]
  user_ids: number[]
  is_active: boolean
  is_system: boolean
}

export interface AdminPermission {
  id: number
  name: string
  role_ids: number[]
  is_active: boolean
}

export interface CatalogItem {
  id: number
  name: string
  version: string
  description: string | null
  status: string
  uploader_id: number | null
  uploaded_at: string
  parameters?: Record<string, unknown> | null
  entrypoint?: string | null
  // MCP 专属
  mcp_type?: string
  command?: string | null
  args?: unknown[] | null
  env?: Record<string, unknown> | null
  url?: string | null
}

export interface DocumentItem {
  id: number
  name: string
  ext: string | null
  size: number | null
  status: string
  chunk_count: number
  owner_id: number
  uploader_name: string | null
  created_at: string
}

// ---------- 用户 ----------
export function listUsers() {
  return http.get<AdminUser[]>('/users').then((r) => r.data)
}
export function toggleUserStatus(id: number) {
  return http.patch<AdminUser>(`/users/${id}/status`).then((r) => r.data)
}
export function updateUserRoles(id: number, role_ids: number[]) {
  return http.patch<AdminUser>(`/users/${id}/roles`, role_ids).then((r) => r.data)
}

// ---------- 角色 ----------
export function listRoles() {
  return http.get<AdminRole[]>('/roles').then((r) => r.data)
}
export function createRole(name: string) {
  return http.post<AdminRole>('/roles', { name }).then((r) => r.data)
}
export function updateRole(id: number, payload: { name?: string; permission_ids?: number[] }) {
  return http.patch<AdminRole>(`/roles/${id}`, payload).then((r) => r.data)
}
export function deleteRole(id: number) {
  return http.delete(`/roles/${id}`).then((r) => r.data)
}
export function toggleRoleStatus(id: number) {
  return http.patch<AdminRole>(`/roles/${id}/status`).then((r) => r.data)
}

// ---------- 权限 ----------
export function listPermissions() {
  return http.get<AdminPermission[]>('/permissions').then((r) => r.data)
}
export function createPermission(name: string) {
  return http.post<AdminPermission>('/permissions', { name }).then((r) => r.data)
}
export function togglePermissionStatus(id: number) {
  return http.patch<AdminPermission>(`/permissions/${id}/status`).then((r) => r.data)
}

// ---------- 通用 catalog（skill / mcp / plugin 结构相同）----------
function catalogApi(resource: string) {
  return {
    list: () => http.get<CatalogItem[]>(`/${resource}`).then((r) => r.data),
    create: (payload: { name: string; version?: string; description?: string | null }) =>
      http.post<CatalogItem>(`/${resource}`, payload).then((r) => r.data),
    publish: (id: number) =>
      http.patch<CatalogItem>(`/${resource}/${id}/publish`).then((r) => r.data),
    uninstall: (id: number) =>
      http.patch<CatalogItem>(`/${resource}/${id}/uninstall`).then((r) => r.data),
    remove: (id: number) => http.delete(`/${resource}/${id}`).then((r) => r.data),
  }
}

export const skillsApi = catalogApi('skills')
export const mcpsApi = catalogApi('mcps')
export const pluginsApi = catalogApi('plugins')

// 新增 MCP（自研：注册一个可运行的 MCP 服务器配置）
export function createMcpConfig(payload: {
  name: string
  version?: string
  description?: string | null
  mcp_type: 'stdio' | 'http'
  command?: string
  args?: unknown[]
  env?: Record<string, unknown>
  url?: string
}) {
  return http.post<CatalogItem>('/mcps', payload).then((r) => r.data)
}

// 上传第三方 MCP（zip 包）
export function uploadMcp(payload: {
  file: File
  name: string
  version?: string
  description?: string | null
}) {
  const form = new FormData()
  form.append('file', payload.file)
  form.append('name', payload.name)
  form.append('version', payload.version ?? '1.0.0')
  if (payload.description) form.append('description', payload.description)
  return http
    .post<CatalogItem>('/mcps/upload', form, {
      headers: { 'Content-Type': 'multipart/form-data' },
      timeout: 60000,
    })
    .then((r) => r.data)
}

// Skill 上传（multipart：含 .py 实现文件 + 参数 JSON Schema + 冒烟测试）
export function uploadSkill(payload: {
  file: File
  name: string
  version?: string
  description?: string | null
  parameters?: string
  entrypoint?: string
  smoke_test?: string
}) {
  const form = new FormData()
  form.append('file', payload.file)
  form.append('name', payload.name)
  form.append('version', payload.version ?? '1.0.0')
  if (payload.description) form.append('description', payload.description)
  if (payload.parameters) form.append('parameters', payload.parameters)
  if (payload.entrypoint) form.append('entrypoint', payload.entrypoint)
  if (payload.smoke_test) form.append('smoke_test', payload.smoke_test)
  return http
    .post<CatalogItem>('/skills', form, {
      headers: { 'Content-Type': 'multipart/form-data' },
      timeout: 30000,
    })
    .then((r) => r.data)
}

// ---------- RAG 文档 ----------
export function listDocuments() {
  return http.get<DocumentItem[]>('/documents').then((r) => r.data)
}
export function uploadDocument(file: File, description?: string, kbId?: number) {
  const form = new FormData()
  form.append('file', file)
  if (description) form.append('description', description)
  if (kbId) form.append('kb_id', String(kbId))
  return http
    .post<DocumentItem>('/documents', form, {
      headers: { 'Content-Type': 'multipart/form-data' },
      timeout: 300000,
    })
    .then((r) => r.data)
}
export function deleteDocument(id: number) {
  return http.delete(`/documents/${id}`).then((r) => r.data)
}

// ---------- 知识库 ----------
export interface KnowledgeBaseItem {
  id: number
  name: string
  description: string | null
  doc_count: number
}

export function listKnowledgeBases() {
  return http.get<KnowledgeBaseItem[]>('/knowledge-bases').then((r) => r.data)
}
export function createKnowledgeBase(name: string, description?: string) {
  return http
    .post<KnowledgeBaseItem>('/knowledge-bases', { name, description })
    .then((r) => r.data)
}
export function deleteKnowledgeBase(id: number) {
  return http.delete(`/knowledge-bases/${id}`).then((r) => r.data)
}
