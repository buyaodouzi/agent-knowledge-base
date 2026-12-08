"""app/schemas/observability.py —— 监控中心出入参模型（span / log / 查询）。"""
from datetime import datetime

from pydantic import BaseModel, ConfigDict


# ---------- Span ----------
class SpanIn(BaseModel):
    """上报一条 span（AI-Platform 埋点调用）。"""

    trace_id: str
    span_id: str
    parent_span_id: str | None = None
    service: str = "ai-platform"
    name: str
    kind: str = "internal"
    status: str = "ok"
    start_time: datetime
    duration_ms: int = 0
    user_id: int | None = None
    username: str | None = None
    conversation_id: int | None = None
    model: str | None = None
    prompt_tokens: int = 0
    completion_tokens: int = 0
    attributes: dict | None = None


class SpanBatchIn(BaseModel):
    """批量上报 span，减少请求次数。"""

    spans: list[SpanIn]


class SpanOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    trace_id: str
    span_id: str
    parent_span_id: str | None
    service: str
    name: str
    kind: str
    status: str
    start_time: datetime
    duration_ms: int
    user_id: int | None
    username: str | None
    conversation_id: int | None
    model: str | None
    prompt_tokens: int
    completion_tokens: int
    attributes: dict | None
    created_at: datetime


# ---------- Log ----------
class LogIn(BaseModel):
    trace_id: str | None = None
    service: str = "ai-platform"
    level: str = "info"
    message: str
    attributes: dict | None = None


class LogBatchIn(BaseModel):
    logs: list[LogIn]


class LogOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    trace_id: str | None
    service: str
    level: str
    message: str
    attributes: dict | None
    created_at: datetime


# ---------- 链路追踪 ----------
class TraceSummary(BaseModel):
    """一条调用链的概要（根 span + 聚合统计）。"""

    trace_id: str
    name: str
    status: str
    start_time: datetime
    duration_ms: int
    span_count: int
    error_count: int
    username: str | None
    conversation_id: int | None
    model: str | None
    total_tokens: int


class TraceDetail(BaseModel):
    trace_id: str
    spans: list[SpanOut]


# ---------- 总览 ----------
class OverviewOut(BaseModel):
    request_count: int
    span_count: int
    error_count: int
    total_prompt_tokens: int
    total_completion_tokens: int
    avg_latency_ms: int
    active_users: int
    active_conversations: int
    llm_call_count: int
    tool_call_count: int
    # 近 24h 按小时的时间序列
    hourly: list[dict]
    # 按服务 / 按模型聚合
    by_service: list[dict]
    by_model: list[dict]


# ---------- 指标监控 ----------
class MetricPoint(BaseModel):
    ts: str
    requests: int = 0
    errors: int = 0
    llm_calls: int = 0
    tool_calls: int = 0
    prompt_tokens: int = 0
    completion_tokens: int = 0
    avg_latency_ms: int = 0


class MetricsOut(BaseModel):
    window_minutes: int
    bucket_minutes: int
    points: list[MetricPoint]
