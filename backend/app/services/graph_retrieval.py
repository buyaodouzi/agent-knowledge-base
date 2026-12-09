"""app/services/graph_retrieval.py —— GraphRAG 图谱增强检索。

在纯向量/关键词检索之上，用「知识图谱」补充召回：把查询命中的实体（概念节点），
沿图谱边扩散到关联的知识页/来源文档，再取出这些文档的切片作为额外候选。

与向量检索互补的场景：用户问的是某个实体（如「向量数据库」），而知识库里该实体的
概念节点是通过 LLM 抽取建立的、文档切片里未必出现原词——图谱能按「实体→文档」的
结构化关系兜住这类召回。

设计原则：fail-open（图谱不可用/无命中时返回空列表），不阻断向量检索主链路。
"""
from __future__ import annotations

from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Chunk, Document, GraphEdge, GraphNode


async def retrieve_by_graph(db: AsyncSession, query: str, top_k: int) -> list[dict]:
    """按 query 命中的实体召回关联文档切片。

    流程：
    1. 用 query 在概念节点（node_type='topic' 且 node_key 前缀 concept:）的 label 上做
       子串匹配（query 含实体名，或实体名含 query 的词），得到命中实体；
    2. 沿图谱边（source/target）扩散一跳，收集所有关联的知识页/来源文档 document_id；
    3. 按 document_id 取这些文档的切片（按 seq 顺序，每文档最多 top_k 条）。

    返回 [{document_id, document_name, chunk_index, content}]；无命中返回 []。
    """
    if not query.strip():
        return []

    q = query.strip()
    # 1. 概念实体子串匹配：实体 label 是 query 的子串（中文实体名通常整词出现），
    #    或 query 是实体名的子串。
    rows = (
        await db.execute(
            select(GraphNode).where(GraphNode.node_key.like("concept:%"))
        )
    ).scalars().all()
    matched = [n for n in rows if n.label and (n.label in q or q in n.label)]

    if not matched:
        return []

    matched_keys = {n.node_key for n in matched}

    # 2. 沿边扩散：找与命中实体相连的其它节点（一跳邻居）
    edges = (
        await db.execute(
            select(GraphEdge).where(
                or_(
                    GraphEdge.source_key.in_(matched_keys),
                    GraphEdge.target_key.in_(matched_keys),
                )
            )
        )
    ).scalars().all()

    neighbor_keys: set[str] = set()
    for e in edges:
        if e.source_key in matched_keys:
            neighbor_keys.add(e.target_key)
        if e.target_key in matched_keys:
            neighbor_keys.add(e.source_key)
    neighbor_keys |= matched_keys

    # 邻居节点里找带 document_id 的知识页/来源节点
    neighbor_nodes = (
        await db.execute(
            select(GraphNode).where(
                GraphNode.node_key.in_(neighbor_keys),
                GraphNode.document_id.is_not(None),
            )
        )
    ).scalars().all()
    doc_ids = sorted({n.document_id for n in neighbor_nodes if n.document_id})

    if not doc_ids:
        return []

    # 3. 取关联文档的切片（每文档 seq 顺序取 top_k；只取 child 小块，父块是冗余上下文不直接返回）
    chunks = (
        await db.execute(
            select(Chunk)
            .where(Chunk.document_id.in_(doc_ids), Chunk.chunk_type == "child")
            .order_by(Chunk.document_id, Chunk.seq)
        )
    ).scalars().all()

    doc_rows = (
        await db.execute(select(Document).where(Document.id.in_(doc_ids)))
    ).scalars().all()
    doc_names = {d.id: d.name for d in doc_rows}

    result: list[dict] = []
    seen_per_doc: dict[int, int] = {}
    for c in chunks:
        if seen_per_doc.get(c.document_id, 0) >= top_k:
            continue
        seen_per_doc[c.document_id] = seen_per_doc.get(c.document_id, 0) + 1
        result.append(
            {
                "document_id": c.document_id,
                "document_name": doc_names.get(c.document_id, ""),
                "chunk_index": c.seq,
                "content": c.content or "",
            }
        )
    return result
