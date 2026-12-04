"""app/services/knowledge_build.py —— 知识资产构建：Wiki 编译 + 图谱规则抽取。

在文档处理完成（ready）时调用，把文档沉淀为知识页与图谱节点/边。
幂等：同一文档重复构建时更新而非重复插入。
"""
from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Document, GraphEdge, GraphNode, WikiPage

# 部门 → 知识页类型（与参考实现的「概念/策略/手册/系统」对应）
DEPARTMENT_TO_TYPE = {
    "研发部": "系统",
    "产品部": "手册",
    "客服部": "手册",
    "安全部": "策略",
    "运维部": "手册",
    "人力资源部": "策略",
}


def _strip_ext(name: str) -> str:
    return name.rsplit(".", 1)[0] if "." in name else name


async def compile_wiki_page(db: AsyncSession, doc: Document, chunks: list[str]) -> WikiPage:
    """文档 ready 后，编译/更新一条 Wiki 知识页。"""
    title = _strip_ext(doc.name)
    page_type = DEPARTMENT_TO_TYPE.get(doc.department or "", "概念")
    key_points = chunks[:3]
    content = "\n\n".join(chunks)

    existing = (
        await db.execute(
            select(WikiPage).where(WikiPage.source_document_id == doc.id)
        )
    ).scalar_one_or_none()

    if existing is not None:
        existing.title = title
        existing.summary = doc.summary
        existing.page_type = page_type
        existing.department = doc.department
        existing.key_points = key_points
        existing.content = content
        existing.source_count = 1
        return existing

    page = WikiPage(
        title=title,
        summary=doc.summary,
        page_type=page_type,
        department=doc.department,
        source_document_id=doc.id,
        key_points=key_points,
        content=content,
        source_count=1,
    )
    db.add(page)
    return page


async def _ensure_node(
    db: AsyncSession,
    node_key: str,
    label: str,
    node_type: str,
    cluster: str | None,
    document_id: int | None,
) -> None:
    existing = (
        await db.execute(select(GraphNode).where(GraphNode.node_key == node_key))
    ).scalar_one_or_none()
    if existing is not None:
        existing.label = label
        existing.node_type = node_type
        existing.cluster = cluster
        existing.document_id = document_id
        return
    db.add(
        GraphNode(
            node_key=node_key,
            label=label,
            node_type=node_type,
            cluster=cluster,
            document_id=document_id,
        )
    )


async def _ensure_edge(db: AsyncSession, source_key: str, target_key: str, relation: str) -> None:
    existing = (
        await db.execute(
            select(GraphEdge).where(
                GraphEdge.source_key == source_key,
                GraphEdge.target_key == target_key,
            )
        )
    ).scalar_one_or_none()
    if existing is not None:
        existing.relation = relation
        return
    db.add(GraphEdge(source_key=source_key, target_key=target_key, relation=relation))


async def extract_graph(db: AsyncSession, doc: Document, chunks: list[str]) -> None:
    """文档 ready 后，按规则抽取图谱节点/边（主题 / 知识页 / 来源文档）。"""
    dept = doc.department or "未分类"
    title = _strip_ext(doc.name)
    topic_key = f"topic:{dept}"
    page_key = f"page:{doc.id}"
    source_key = f"source:{doc.id}"

    await _ensure_node(db, topic_key, dept, "topic", dept, None)
    await _ensure_node(db, page_key, title, "knowledge_page", dept, doc.id)
    await _ensure_node(db, source_key, title, "doc_source", dept, doc.id)

    await _ensure_edge(db, topic_key, page_key, "包含")
    await _ensure_edge(db, page_key, source_key, "来源于")
