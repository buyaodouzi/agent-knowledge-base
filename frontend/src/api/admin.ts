// frontend/src/api/admin.ts —— 管理后台接口封装（用户/角色/权限/skill/mcp）。
import http from './http'

export interface AdminUser {
  id: number
  username: string
  name: string
  email: string | null
  role_ids: number[]
  is_active: boolean
  models: string[]
  agents: string[]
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
  storage_path?: string | null
}

export interface DocumentItem {
  id: number
  kb_id: number
  name: string
  ext: string | null
  size: number | null
  status: string
  chunk_count: number
  summary: string | null
  department: string | null
  permission_level: string
  owner_id: number
  uploader_name: string | null
  created_at: string
  updated_at: string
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

// ---------- 通用 catalog（skill / mcp 结构相同）----------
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

// 注册 MCP 连接（连接远程 http 端点）
export function createMcpConfig(payload: {
  name: string
  version?: string
  description?: string | null
  url: string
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
export function uploadDocument(file: File, kbId?: number) {
  const form = new FormData()
  form.append('file', file)
  if (kbId) form.append('kb_id', String(kbId))
  return http
    .post<DocumentItem>('/documents', form, {
      headers: { 'Content-Type': 'multipart/form-data' },
      timeout: 300000,
    })
    .then((r) => r.data)
}
export function getDocumentDetail(id: number) {
  return http.get<DocumentItem>(`/documents/${id}`).then((r) => r.data)
}
export function deleteDocument(id: number) {
  return http.delete(`/documents/${id}`).then((r) => r.data)
}

export interface ProcessStage {
  key: string
  label: string
  status: string
}
export interface DocumentProcessing {
  document_id: number
  status: string
  current_stage: string
  progress: number
  error_msg: string | null
  doc_status: string
  stages: ProcessStage[]
}
export function getDocumentProcessing(id: number) {
  return http.get<DocumentProcessing>(`/documents/${id}/processing`).then((r) => r.data)
}
export function submitDocumentMetadata(
  id: number,
  payload: { summary: string; department: string; permission_level: string },
) {
  return http.post<DocumentItem>(`/documents/${id}/metadata`, payload).then((r) => r.data)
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

export interface KnowledgeOverview {
  kb_count: number
  doc_count: number
  chunk_count: number
  ready_count: number
  processing_count: number
  failed_count: number
  departments: { department: string; count: number }[]
  recent_documents: DocumentItem[]
}
export function getKnowledgeBaseOverview() {
  return http.get<KnowledgeOverview>('/knowledge-bases/overview').then((r) => r.data)
}

// ---------- 模型接入（LLM 管理）----------
export interface LlmProvider {
  id: number
  purpose: number
  provider: string
  model: string
  api_base: string | null
  has_key: boolean
  api_key_masked: string
  dimension: number | null
  num_ctx: number | null
  is_default: number
  enabled: number
  remark: string | null
  created_at: string
}

export function listLlmProviders() {
  return http.get<LlmProvider[]>('/llm-providers').then((r) => r.data)
}
export function createLlmProvider(payload: {
  purpose?: number
  provider: string
  model: string
  api_base?: string | null
  api_key?: string | null
  num_ctx?: number | null
  is_default?: number
  enabled?: number
  remark?: string | null
}) {
  return http.post<LlmProvider>('/llm-providers', payload).then((r) => r.data)
}
export function updateLlmProvider(
  id: number,
  payload: Partial<{
    provider: string
    model: string
    api_base: string | null
    api_key: string | null
    num_ctx: number | null
    is_default: number
    enabled: number
    remark: string | null
  }>,
) {
  return http.patch<LlmProvider>(`/llm-providers/${id}`, payload).then((r) => r.data)
}
export function deleteLlmProvider(id: number) {
  return http.delete(`/llm-providers/${id}`).then((r) => r.data)
}

export interface ModelCatalogItem {
  provider: string
  api_base: string
  models: string[]
}
export function getLlmCatalog() {
  return http.get<ModelCatalogItem[]>('/llm-providers/catalog').then((r) => r.data)
}
export function getOllamaModels() {
  return http.get<{ models: string[] }>('/llm-providers/ollama-models').then((r) => r.data.models)
}

export function getUserModels(userId: number) {
  return http.get<number[]>(`/users/${userId}/models`).then((r) => r.data)
}
export function setUserModels(userId: number, modelIds: number[]) {
  return http.put<number[]>(`/users/${userId}/models`, modelIds).then((r) => r.data)
}
export function getUserAgents(userId: number) {
  return http.get<number[]>(`/users/${userId}/agents`).then((r) => r.data)
}
export function setUserAgents(userId: number, agentIds: number[]) {
  return http.put<number[]>(`/users/${userId}/agents`, agentIds).then((r) => r.data)
}

export interface QuotaItem {
  user_id: number
  username: string
  name: string
  models: string[]
  model_ids: number[]
  quota_tokens: number
  used_tokens: number
  quota_points: number
  used_points: number
  enabled: number
}
export function listQuota() {
  return http.get<QuotaItem[]>('/llm/quota').then((r) => r.data)
}
export function upsertQuota(
  userId: number,
  payload: {
    quota_tokens?: number
    quota_points?: number
    enabled: number
    model_ids: number[]
  },
) {
  return http.put<QuotaItem>(`/llm/quota/${userId}`, payload).then((r) => r.data)
}
export function rechargeQuota(userId: number, amountYuan: number) {
  return http
    .post<{ ok: boolean; points: number; quota_points: number; used_points: number }>(
      '/llm/quota/recharge',
      { user_id: userId, amount_yuan: amountYuan },
    )
    .then((r) => r.data)
}

export interface UserWithModels {
  user_id: number
  username: string
  name: string
  models: string[]
  model_ids: number[]
}
export function listUsersWithModels() {
  return http.get<UserWithModels[]>('/users/with-models').then((r) => r.data)
}

export function getQuotaPool() {
  return http.get<{ total_quota: number }>('/llm/quota/pool').then((r) => r.data)
}
export function setQuotaPool(totalQuota: number) {
  return http
    .put<{ total_quota: number }>('/llm/quota/pool', { total_quota: totalQuota })
    .then((r) => r.data)
}

export interface UsageItem {
  model_id: number
  model: string
  prompt_tokens: number
  completion_tokens: number
  total_tokens: number
  count: number
  points: number
}
export function queryUsage(userId: number, start?: string, end?: string) {
  const params: Record<string, string> = { user_id: String(userId) }
  if (start) params.start = start
  if (end) params.end = end
  return http.get<UsageItem[]>('/llm/quota/usage', { params }).then((r) => r.data)
}

// ---------- 内置工具 ----------
export interface AgentTool {
  id: number
  code: string
  name: string
  description: string | null
  params_schema: Record<string, unknown> | null
  tool_type: string
  method: string | null
  url: string | null
  headers: Record<string, unknown> | null
  body_template: string | null
  expression_template: string | null
  enabled: number
  require_permission: string | null
}
export interface ToolPayload {
  code: string
  name: string
  description?: string | null
  params_schema?: Record<string, unknown> | null
  tool_type: string
  method?: string | null
  url?: string | null
  headers?: Record<string, unknown> | null
  body_template?: string | null
  expression_template?: string | null
  enabled: number
  require_permission?: string | null
}
export function listTools() {
  return http.get<AgentTool[]>('/tools').then((r) => r.data)
}
export function createTool(payload: ToolPayload) {
  return http.post<AgentTool>('/tools', payload).then((r) => r.data)
}
export function updateTool(id: number, payload: ToolPayload) {
  return http.patch<AgentTool>(`/tools/${id}`, payload).then((r) => r.data)
}
export function deleteTool(id: number) {
  return http.delete<{ ok: boolean }>(`/tools/${id}`).then((r) => r.data)
}

// ---------- Agent 配置 ----------
export interface Agent {
  id: number
  name: string
  description: string | null
  model: string
  system_prompt: string | null
  temperature: number
  tool_ids: number[]
  skill_ids: number[]
  mcp_ids: number[]
  kb_ids: number[]
  is_default: boolean
  enabled: number
  kind: string
}
export interface AgentPayload {
  name: string
  description?: string | null
  model: string
  system_prompt?: string | null
  temperature: number
  tool_ids: number[]
  skill_ids: number[]
  mcp_ids: number[]
  kb_ids: number[]
  is_default: boolean
  enabled: number
}
export function listAgents() {
  return http.get<Agent[]>('/agents').then((r) => r.data)
}
export function createAgent(payload: AgentPayload) {
  return http.post<Agent>('/agents', payload).then((r) => r.data)
}
export function updateAgent(id: number, payload: AgentPayload) {
  return http.patch<Agent>(`/agents/${id}`, payload).then((r) => r.data)
}
export function deleteAgent(id: number) {
  return http.delete<{ ok: boolean }>(`/agents/${id}`).then((r) => r.data)
}

// ---------- Wiki 知识库 ----------
export interface WikiPage {
  id: number
  title: string
  summary: string | null
  page_type: string
  department: string | null
  source_count: number
  key_points: string[] | null
  created_at: string
  updated_at: string
}
export interface WikiPageDetail extends WikiPage {
  content: string | null
  source_document_id: number | null
}
export function listWiki(params?: { search?: string; page_type?: string; department?: string }) {
  return http.get<WikiPage[]>('/wiki', { params }).then((r) => r.data)
}
export function getWikiDetail(id: number) {
  return http.get<WikiPageDetail>(`/wiki/${id}`).then((r) => r.data)
}

// ---------- 知识图谱 ----------
export interface GraphNodeItem {
  node_key: string
  label: string
  node_type: string
  cluster: string | null
  document_id: number | null
}
export interface GraphEdgeItem {
  source_key: string
  target_key: string
  relation: string | null
}
export interface GraphData {
  overview: {
    node_count: number
    edge_count: number
    topic_node_count: number
    knowledge_page_node_count: number
    source_node_count: number
  }
  nodes: GraphNodeItem[]
  edges: GraphEdgeItem[]
}
export function getKnowledgeGraph() {
  return http.get<GraphData>('/knowledge-graph').then((r) => r.data)
}

// ---------- 检索问答 ----------
export interface RetrieveChunk {
  document_id: number
  document_name: string
  chunk_index: number
  content: string
  score: number
}
export interface RelationshipEvidence {
  document_id: number
  document_name: string
}
export interface Relationship {
  source: string
  target: string
  relation: string
  path: string[]
  kind: string
  description: string
  evidence: RelationshipEvidence[]
}
export interface RetrieveResponse {
  chunks: RetrieveChunk[]
  relationships: Relationship[]
  relationship_answer: string | null
}
export function retrieveQuery(query: string, topK = 5) {
  return http.post<RetrieveResponse>('/retrieve', { query, top_k: topK }).then((r) => r.data)
}

// ---------- 评估与优化 ----------
export interface EvalMetric {
  code: string
  name: string
  desc: string
  value: number
  tag: string
  tone: string
}
export interface EvalCaseItem {
  question_code: string
  question: string
  passed: number
  hit_page: string | null
  expected_page: string | null
}
export interface EvalLatest {
  score: number
  case_total: number
  case_pass: number
  full_score_metrics: number
  pending_diagnosis: number
  latency_ms: number
  generated_at: string
  metrics: EvalMetric[]
  cases: EvalCaseItem[]
}
export function getEvaluationLatest() {
  return http.get<EvalLatest>('/evaluation/latest').then((r) => r.data)
}
export interface EvalRunResult {
  report_id: number
  score: number
  case_total: number
  case_pass: number
  full_score_metrics: number
  pending_diagnosis: number
  latency_ms: number
}
export function runEvaluation(questionCodes?: string[]) {
  return http
    .post<EvalRunResult>('/evaluation/run', questionCodes ? { question_codes: questionCodes } : {})
    .then((r) => r.data)
}

// ---------- 检索策略配置 ----------
export interface RetrieveConfig {
  retrieve_mode: string
  retrieve_query_rewrite: boolean
  retrieve_hyde: boolean
  graph_retrieval_enabled: boolean
  graph_retrieval_top_k: number
  rrf_k: number
  retrieve_top_n: number
  retrieve_top_k: number
  retrieve_score_threshold: number
  chunk_strategy: string
  chunk_size: number
  chunk_overlap: number
}
export interface RetrieveConfigPatch {
  retrieve_mode?: string
  retrieve_query_rewrite?: boolean
  retrieve_hyde?: boolean
  graph_retrieval_enabled?: boolean
  graph_retrieval_top_k?: number
  rrf_k?: number
}
export function getRetrieveConfig() {
  return http.get<RetrieveConfig>('/retrieve-config').then((r) => r.data)
}
export function updateRetrieveConfig(payload: RetrieveConfigPatch) {
  return http.put<RetrieveConfig>('/retrieve-config', payload).then((r) => r.data)
}

// ---------- 多 Agent 编排 ----------
export interface OrchestrationBrief {
  id: number
  name: string
  description: string | null
  supervisor_agent_id: number
  mode: string
  budget_points: number
  human_review: number
  enabled: number
  member_count: number
  created_at: string
}
export interface OrchestrationMember {
  agent_id: number
  role: string
  order_seq: number
  enabled: number
  agent: Agent | null
}
export interface OrchestrationDetail {
  id: number
  name: string
  description: string | null
  supervisor_agent_id: number
  mode: string
  budget_points: number
  human_review: number
  enabled: number
  supervisor: Agent | null
  members: OrchestrationMember[]
}
export interface OrchestrationPayload {
  name: string
  description?: string | null
  supervisor_agent_id: number
  budget_points?: number
  human_review?: number
  enabled?: number
  members: { agent_id: number; order_seq: number; enabled?: number }[]
}
export function listOrchestrations() {
  return http.get<OrchestrationBrief[]>('/orchestrations').then((r) => r.data)
}
export function getOrchestration(id: number) {
  return http.get<OrchestrationDetail>(`/orchestrations/${id}`).then((r) => r.data)
}
export function createOrchestration(payload: OrchestrationPayload) {
  return http.post<OrchestrationDetail>('/orchestrations', payload).then((r) => r.data)
}
export function updateOrchestration(id: number, payload: OrchestrationPayload) {
  return http.patch<OrchestrationDetail>(`/orchestrations/${id}`, payload).then((r) => r.data)
}
export function deleteOrchestration(id: number) {
  return http.delete(`/orchestrations/${id}`).then((r) => r.data)
}

export interface OrchestrationRun {
  id: number
  orchestration_id: number
  trace_id: string | null
  status: string
  latency_ms: number
  total_points: number
  error_msg: string | null
  created_at: string
}
export interface OrchestrationStepDetail {
  step_no: number
  agent_id: number | null
  role: string
  instruction: string | null
  output: string | null
  tokens: number
  points: number
  latency_ms: number
}
export interface OrchestrationRunDetail extends OrchestrationRun {
  input: string | null
  output: string | null
  plan: Array<{ agent_id: number; instruction: string }> | null
  steps: OrchestrationStepDetail[]
}
export function listOrchestrationRuns(orchId: number) {
  return http.get<OrchestrationRun[]>(`/orchestrations/${orchId}/runs`).then((r) => r.data)
}
export function getOrchestrationRun(runId: number) {
  return http.get<OrchestrationRunDetail>(`/orchestrations/runs/${runId}`).then((r) => r.data)
}
