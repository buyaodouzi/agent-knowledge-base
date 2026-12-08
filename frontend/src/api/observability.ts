// frontend/src/api/observability.ts —— 监控中心接口（总览 / 链路追踪 / 日志查询 / 指标监控）。
import http from './http'

// ---------- 总览 ----------
export interface HourlyPoint {
  ts: string
  count: number
  errors: number
  tokens: number
}
export interface ServiceAgg {
  service: string
  count: number
  tokens: number
  avg_latency_ms: number
}
export interface ModelAgg {
  model: string
  count: number
  tokens: number
}
export interface Overview {
  request_count: number
  span_count: number
  error_count: number
  total_prompt_tokens: number
  total_completion_tokens: number
  avg_latency_ms: number
  active_users: number
  active_conversations: number
  llm_call_count: number
  tool_call_count: number
  hourly: HourlyPoint[]
  by_service: ServiceAgg[]
  by_model: ModelAgg[]
}

// ---------- 链路追踪 ----------
export interface TraceSummary {
  trace_id: string
  name: string
  status: string
  start_time: string
  duration_ms: number
  span_count: number
  error_count: number
  username: string
  conversation_id: number | null
  model: string | null
  total_tokens: number
}
export interface Span {
  id: number
  trace_id: string
  span_id: string
  parent_span_id: string | null
  service: string
  name: string
  kind: string
  status: string
  start_time: string
  duration_ms: number
  user_id: number | null
  username: string
  conversation_id: number | null
  model: string | null
  prompt_tokens: number
  completion_tokens: number
  attributes: Record<string, unknown> | null
  created_at: string
}
export interface TraceDetail {
  trace_id: string
  spans: Span[]
}

// ---------- 日志 ----------
export interface TraceLogItem {
  id: number
  trace_id: string | null
  service: string
  level: string
  message: string
  attributes: Record<string, unknown> | null
  created_at: string
}

// ---------- 指标 ----------
export interface MetricPoint {
  ts: string
  requests: number
  errors: number
  llm_calls: number
  tool_calls: number
  prompt_tokens: number
  completion_tokens: number
  avg_latency_ms: number
}
export interface Metrics {
  window_minutes: number
  bucket_minutes: number
  points: MetricPoint[]
}

// ---------- 接口 ----------
export function getOverview() {
  return http.get<Overview>('/observability/overview').then((r) => r.data)
}

export function listTraces(params?: {
  limit?: number
  username?: string
  conversation_id?: number
  status?: string
}) {
  return http.get<TraceSummary[]>('/observability/traces', { params }).then((r) => r.data)
}

export function getTraceDetail(traceId: string) {
  return http.get<TraceDetail>(`/observability/traces/${traceId}`).then((r) => r.data)
}

export function queryLogs(params?: {
  limit?: number
  level?: string
  service?: string
  trace_id?: string
  keyword?: string
}) {
  return http.get<TraceLogItem[]>('/observability/logs', { params }).then((r) => r.data)
}

export function getMetrics(windowMinutes: number, bucketMinutes: number) {
  return http
    .get<Metrics>('/observability/metrics', {
      params: { window_minutes: windowMinutes, bucket_minutes: bucketMinutes },
    })
    .then((r) => r.data)
}
