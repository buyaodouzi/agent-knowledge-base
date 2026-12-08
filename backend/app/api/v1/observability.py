"""app/api/v1/observability.py —— 监控中心：span / log 采集与查询。

数据流：AI-Platform 在请求链路里埋点，批量 POST span / log 到本接口（携带
service_api_key 或用户 JWT），落库 MySQL；管理后台前端通过 GET 接口查询、
聚合、可视化。

采集接口（写）必须轻量、容错：批量写入、异常不拖垮调用方（返回 5xx 即可，
AI-Platform 端埋点一律 fail-open）。
"""
from __future__ import annotations

from datetime import datetime, timedelta

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_admin_user
from app.db.session import get_db
from app.models import TraceLog, TraceSpan, UserLogin
from app.schemas.observability import (
    LogBatchIn,
    LogOut,
    MetricsOut,
    MetricPoint,
    OverviewOut,
    SpanBatchIn,
    SpanOut,
    TraceDetail,
    TraceSummary,
)

router = APIRouter()


# ---------- 采集（写） ----------
@router.post("/spans")
async def ingest_spans(
    payload: SpanBatchIn,
    db: AsyncSession = Depends(get_db),
    current_user: UserLogin = Depends(get_current_admin_user),
) -> dict:
    """批量写入 span。返回写入条数。"""
    if not payload.spans:
        return {"ok": True, "count": 0}
    db.add_all(
        [
            TraceSpan(
                trace_id=s.trace_id,
                span_id=s.span_id,
                parent_span_id=s.parent_span_id,
                service=s.service,
                name=s.name,
                kind=s.kind,
                status=s.status,
                start_time=s.start_time,
                duration_ms=s.duration_ms,
                user_id=s.user_id,
                username=s.username,
                conversation_id=s.conversation_id,
                model=s.model,
                prompt_tokens=s.prompt_tokens,
                completion_tokens=s.completion_tokens,
                attributes=s.attributes,
            )
            for s in payload.spans
        ]
    )
    await db.commit()
    return {"ok": True, "count": len(payload.spans)}


@router.post("/logs")
async def ingest_logs(
    payload: LogBatchIn,
    db: AsyncSession = Depends(get_db),
    current_user: UserLogin = Depends(get_current_admin_user),
) -> dict:
    """批量写入结构化日志。"""
    if not payload.logs:
        return {"ok": True, "count": 0}
    db.add_all(
        [
            TraceLog(
                trace_id=l.trace_id,
                service=l.service,
                level=l.level,
                message=l.message,
                attributes=l.attributes,
            )
            for l in payload.logs
        ]
    )
    await db.commit()
    return {"ok": True, "count": len(payload.logs)}


# ---------- 链路追踪 ----------
@router.get("/traces", response_model=list[TraceSummary])
async def list_traces(
    limit: int = Query(50, ge=1, le=200),
    username: str | None = None,
    conversation_id: int | None = None,
    status: str | None = None,
    db: AsyncSession = Depends(get_db),
    current_user: UserLogin = Depends(get_current_admin_user),
) -> list[TraceSummary]:
    """列出最近调用链（根 span 概览）。按根 span 开始时间倒序。"""
    # 根 span = parent_span_id IS NULL；直接取根，避免按 start_time 等值 join 造成重复
    stmt = select(TraceSpan).where(TraceSpan.parent_span_id.is_(None))
    if username:
        stmt = stmt.where(TraceSpan.username == username)
    if conversation_id:
        stmt = stmt.where(TraceSpan.conversation_id == conversation_id)
    if status:
        stmt = stmt.where(TraceSpan.status == status)
    stmt = stmt.order_by(TraceSpan.start_time.desc(), TraceSpan.id.desc()).limit(limit)
    roots = (await db.execute(stmt)).scalars().all()

    # 批量统计每个 trace 的 span 数 / 错误数 / token 总数
    agg_stmt = (
        select(
            TraceSpan.trace_id,
            func.count().label("span_count"),
            func.sum(func.if_(TraceSpan.status == "error", 1, 0)).label("error_count"),
            func.coalesce(func.sum(TraceSpan.prompt_tokens + TraceSpan.completion_tokens), 0).label("total_tokens"),
        )
        .where(TraceSpan.trace_id.in_([r.trace_id for r in roots]))
        .group_by(TraceSpan.trace_id)
    ) if roots else None
    agg = {}
    if agg_stmt is not None:
        for tid, sc, ec, tt in (await db.execute(agg_stmt)).all():
            agg[tid] = (int(sc), int(ec or 0), int(tt or 0))

    return [
        TraceSummary(
            trace_id=r.trace_id,
            name=r.name,
            status=r.status,
            start_time=r.start_time,
            duration_ms=r.duration_ms,
            span_count=agg.get(r.trace_id, (0, 0, 0))[0],
            error_count=agg.get(r.trace_id, (0, 0, 0))[1],
            total_tokens=agg.get(r.trace_id, (0, 0, 0))[2],
            username=r.username,
            conversation_id=r.conversation_id,
            model=r.model,
        )
        for r in roots
    ]


@router.get("/traces/{trace_id}", response_model=TraceDetail)
async def get_trace(
    trace_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: UserLogin = Depends(get_current_admin_user),
) -> TraceDetail:
    """返回某条调用链的全部 span（按开始时间升序）。"""
    spans = (
        await db.execute(
            select(TraceSpan)
            .where(TraceSpan.trace_id == trace_id)
            .order_by(TraceSpan.start_time, TraceSpan.id)
        )
    ).scalars().all()
    if not spans:
        raise HTTPException(404, "调用链不存在")
    return TraceDetail(trace_id=trace_id, spans=[SpanOut.model_validate(s) for s in spans])


# ---------- 总览 ----------
@router.get("/overview", response_model=OverviewOut)
async def overview(
    db: AsyncSession = Depends(get_db),
    current_user: UserLogin = Depends(get_current_admin_user),
) -> OverviewOut:
    """监控总览：近 24h 请求/错误/token/延迟 + 按小时序列 + 服务/模型聚合。"""
    since = datetime.now() - timedelta(hours=24)

    base = (await db.execute(
        select(
            func.count(func.distinct(TraceSpan.trace_id)).label("request_count"),
            func.count(TraceSpan.id).label("span_count"),
            func.coalesce(func.sum(func.if_(TraceSpan.status == "error", 1, 0)), 0),
            func.coalesce(func.sum(TraceSpan.prompt_tokens), 0),
            func.coalesce(func.sum(TraceSpan.completion_tokens), 0),
            func.coalesce(func.avg(TraceSpan.duration_ms), 0),
            func.count(func.distinct(TraceSpan.user_id)),
            func.count(func.distinct(TraceSpan.conversation_id)),
            func.coalesce(func.sum(func.if_(TraceSpan.kind == "llm", 1, 0)), 0),
            func.coalesce(func.sum(func.if_(TraceSpan.kind == "tool", 1, 0)), 0),
        ).where(TraceSpan.start_time >= since)
    )).one()

    hourly = (
        await db.execute(
            select(
                func.date_format(TraceSpan.start_time, "%Y-%m-%d %H:00").label("bucket"),
                func.count(func.distinct(TraceSpan.trace_id)),
                func.coalesce(func.sum(func.if_(TraceSpan.status == "error", 1, 0)), 0),
                func.coalesce(func.sum(TraceSpan.prompt_tokens + TraceSpan.completion_tokens), 0),
            )
            .where(TraceSpan.start_time >= since)
            .group_by("bucket")
            .order_by("bucket")
        )
    ).all()

    by_service = (
        await db.execute(
            select(
                TraceSpan.service,
                func.count(),
                func.coalesce(func.sum(TraceSpan.prompt_tokens + TraceSpan.completion_tokens), 0),
                func.coalesce(func.avg(TraceSpan.duration_ms), 0),
            )
            .where(TraceSpan.start_time >= since)
            .group_by(TraceSpan.service)
        )
    ).all()

    by_model = (
        await db.execute(
            select(
                TraceSpan.model,
                func.count(),
                func.coalesce(func.sum(TraceSpan.prompt_tokens + TraceSpan.completion_tokens), 0),
            )
            .where(TraceSpan.start_time >= since, TraceSpan.model.is_not(None))
            .group_by(TraceSpan.model)
        )
    ).all()

    return OverviewOut(
        request_count=int(base[0] or 0),
        span_count=int(base[1] or 0),
        error_count=int(base[2] or 0),
        total_prompt_tokens=int(base[3] or 0),
        total_completion_tokens=int(base[4] or 0),
        avg_latency_ms=int(base[5] or 0),
        active_users=int(base[6] or 0),
        active_conversations=int(base[7] or 0),
        llm_call_count=int(base[8] or 0),
        tool_call_count=int(base[9] or 0),
        hourly=[
            {
                "ts": b,
                "count": int(c or 0),
                "errors": int(e or 0),
                "tokens": int(t or 0),
            }
            for b, c, e, t in hourly
        ],
        by_service=[
            {"service": s, "count": int(c or 0), "tokens": int(t or 0), "avg_latency_ms": int(l or 0)}
            for s, c, t, l in by_service
        ],
        by_model=[
            {"model": m or "未标注", "count": int(c or 0), "tokens": int(t or 0)}
            for m, c, t in by_model
        ],
    )


# ---------- 指标监控 ----------
@router.get("/metrics", response_model=MetricsOut)
async def metrics(
    window_minutes: int = Query(60, ge=5, le=60 * 24 * 7),
    bucket_minutes: int = Query(5, ge=1, le=60),
    db: AsyncSession = Depends(get_db),
    current_user: UserLogin = Depends(get_current_admin_user),
) -> MetricsOut:
    """时间序列指标：按时间桶聚合请求/错误/LLM/工具/token/延迟。"""
    since = datetime.now() - timedelta(minutes=window_minutes)
    # 按分钟取整聚合。bucket_minutes 粒度通过前端/调用方传入，但 date_format 到分钟即可，
    # 更粗的桶由前端合并；这里统一按分钟返回最细粒度。
    rows = (
        await db.execute(
            select(
                func.date_format(TraceSpan.start_time, "%Y-%m-%d %H:%i").label("bucket"),
                func.count(func.distinct(TraceSpan.trace_id)),
                func.coalesce(func.sum(func.if_(TraceSpan.status == "error", 1, 0)), 0),
                func.coalesce(func.sum(func.if_(TraceSpan.kind == "llm", 1, 0)), 0),
                func.coalesce(func.sum(func.if_(TraceSpan.kind == "tool", 1, 0)), 0),
                func.coalesce(func.sum(TraceSpan.prompt_tokens), 0),
                func.coalesce(func.sum(TraceSpan.completion_tokens), 0),
                func.coalesce(func.avg(TraceSpan.duration_ms), 0),
            )
            .where(TraceSpan.start_time >= since)
            .group_by("bucket")
            .order_by("bucket")
        )
    ).all()

    points = [
        MetricPoint(
            ts=b,
            requests=int(c or 0),
            errors=int(e or 0),
            llm_calls=int(l or 0),
            tool_calls=int(t or 0),
            prompt_tokens=int(p or 0),
            completion_tokens=int(cmp or 0),
            avg_latency_ms=int(avg or 0),
        )
        for b, c, e, l, t, p, cmp, avg in rows
    ]
    return MetricsOut(window_minutes=window_minutes, bucket_minutes=bucket_minutes, points=points)


# ---------- 日志查询 ----------
@router.get("/logs", response_model=list[LogOut])
async def query_logs(
    limit: int = Query(100, ge=1, le=500),
    level: str | None = None,
    service: str | None = None,
    trace_id: str | None = None,
    keyword: str | None = None,
    db: AsyncSession = Depends(get_db),
    current_user: UserLogin = Depends(get_current_admin_user),
) -> list[LogOut]:
    """查询结构化日志（倒序）。"""
    stmt = select(TraceLog)
    if level:
        stmt = stmt.where(TraceLog.level == level)
    if service:
        stmt = stmt.where(TraceLog.service == service)
    if trace_id:
        stmt = stmt.where(TraceLog.trace_id == trace_id)
    if keyword:
        stmt = stmt.where(TraceLog.message.like(f"%{keyword}%"))
    stmt = stmt.order_by(TraceLog.created_at.desc(), TraceLog.id.desc()).limit(limit)
    rows = (await db.execute(stmt)).scalars().all()
    return [LogOut.model_validate(r) for r in rows]
