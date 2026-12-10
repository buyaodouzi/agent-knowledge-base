"""app/api/v1/graph.py —— 知识图谱接口：节点/边 + 概览统计。"""
from __future__ import annotations

from fastapi import APIRouter, Depends
from pydantic import BaseModel, ConfigDict
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_admin_user, get_visible_document_ids
from app.db.session import get_db
from app.models import GraphEdge, GraphNode, UserLogin

router = APIRouter()


class GraphNodeOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    node_key: str
    label: str
    node_type: str
    cluster: str | None
    document_id: int | None


class GraphEdgeOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    source_key: str
    target_key: str
    relation: str | None


class GraphOverview(BaseModel):
    node_count: int
    edge_count: int
    topic_node_count: int
    knowledge_page_node_count: int
    source_node_count: int


class GraphOut(BaseModel):
    overview: GraphOverview
    nodes: list[GraphNodeOut]
    edges: list[GraphEdgeOut]


@router.get("", response_model=GraphOut)
async def get_graph(
    db: AsyncSession = Depends(get_db),
    current_user: UserLogin = Depends(get_current_admin_user),
) -> GraphOut:
    nodes = (await db.execute(select(GraphNode).order_by(GraphNode.id))).scalars().all()
    edges = (await db.execute(select(GraphEdge).order_by(GraphEdge.id))).scalars().all()

    # 权限过滤：非管理员只看公开/自己的文档对应的节点与边（无 document_id 的结构节点如 topic 保留）
    visible_ids = await get_visible_document_ids(db, current_user)
    if visible_ids is not None:
        nodes = [n for n in nodes if n.document_id is None or n.document_id in visible_ids]
        visible_keys = {n.node_key for n in nodes}
        edges = [e for e in edges if e.source_key in visible_keys and e.target_key in visible_keys]

    type_counts: dict[str, int] = {}
    for n in nodes:
        type_counts[n.node_type] = type_counts.get(n.node_type, 0) + 1
    overview = GraphOverview(
        node_count=len(nodes),
        edge_count=len(edges),
        topic_node_count=type_counts.get("topic", 0),
        knowledge_page_node_count=type_counts.get("knowledge_page", 0),
        source_node_count=type_counts.get("doc_source", 0),
    )
    return GraphOut(
        overview=overview,
        nodes=[GraphNodeOut.model_validate(n) for n in nodes],
        edges=[GraphEdgeOut.model_validate(e) for e in edges],
    )
