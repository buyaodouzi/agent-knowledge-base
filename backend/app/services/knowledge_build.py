"""app/services/knowledge_build.py —— 知识资产构建：Wiki 编译 + 图谱抽取。

文档处理完成（ready）时调用，把文档沉淀为知识页与图谱节点/边。
- compile_wiki_page：LLM 自动编译简介/要点（fail-open：LLM 不可用则回退规则拼接）。
- extract_graph：LLM 抽取实体/关系（fail-open：回退规则抽取 topic/page/source 三类固定节点）。

幂等：同一文档重复构建时更新而非重复插入。
"""
from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Document, GraphEdge, GraphNode, WikiPage
from app.services import llm_client

# 部门 → 知识页类型（与参考实现的「概念/策略/手册/系统」对应）
DEPARTMENT_TO_TYPE = {
    "研发部": "系统",
    "产品部": "手册",
    "客服部": "手册",
    "安全部": "策略",
    "运维部": "手册",
    "人力资源部": "策略",
}
# LLM 抽取实体时允许的节点类型
ALLOWED_NODE_TYPES = {"topic", "doc_source", "knowledge_page"}
# 单次编译送入 LLM 的正文上限（字符），控制 token 与成本
_LLM_CONTENT_LIMIT = 6000


def _strip_ext(name: str) -> str:
    return name.rsplit(".", 1)[0] if "." in name else name


def _content_preview(chunks: list[str]) -> str:
    """取前若干个切片拼接，截断到 _LLM_CONTENT_LIMIT 字符。"""
    text = "\n\n".join(chunks)
    return text[:_LLM_CONTENT_LIMIT]


async def _llm_compile_wiki(db: AsyncSession, doc: Document, chunks: list[str]) -> dict | None:
    """LLM 生成知识页元数据 {summary, page_type, key_points}；失败返回 None。"""
    cfg = await llm_client.resolve_chat_config(db)
    if cfg is None:
        return None
    preview = _content_preview(chunks)
    if not preview:
        return None
    prompt = (
        "你是企业知识库的编辑。请阅读下面的文档内容，生成知识页元数据。\n"
        f"文档名：{doc.name}\n"
        f"所属部门：{doc.department or '未分类'}\n\n"
        "请输出一个 JSON 对象，字段如下：\n"
        '- "summary"：一句话简介，不超过 80 字；\n'
        '- "page_type"：页面类型，只能取 概念/系统/手册/策略 之一；\n'
        '- "key_points"：3~5 条知识要点，每条不超过 30 字。\n'
        "只输出 JSON，不要解释。\n\n"
        f"文档内容：\n{preview}"
    )
    return await llm_client.chat_json(
        [{"role": "user", "content": prompt}],
        cfg=cfg,
        temperature=0.1,
        max_tokens=800,
    )


async def _llm_extract_graph(db: AsyncSession, doc: Document, chunks: list[str]) -> dict | None:
    """LLM 抽取图谱实体与关系 {entities:[{name,type,cluster}], relations:[{source,target,relation}]}；失败返回 None。"""
    cfg = await llm_client.resolve_chat_config(db)
    if cfg is None:
        return None
    preview = _content_preview(chunks)
    if not preview:
        return None
    prompt = (
        "你是知识图谱构建助手。请从下面的文档内容中抽取实体与关系。\n"
        f"文档名：{doc.name}\n"
        f"所属部门：{doc.department or '未分类'}\n\n"
        "请输出一个 JSON 对象，字段如下：\n"
        '- "entities"：实体列表，每个实体 {"name": 名称, "type": 类型(概念/系统/流程/术语), "cluster": 聚类名}；\n'
        '- "relations"：关系列表，每个 {"source": 实体名, "target": 实体名, "relation": 关系语义}。\n'
        "实体控制在 3~8 个，关系控制在 2~8 条。只输出 JSON，不要解释。\n\n"
        f"文档内容：\n{preview}"
    )
    return await llm_client.chat_json(
        [{"role": "user", "content": prompt}],
        cfg=cfg,
        temperature=0.1,
        max_tokens=1500,
    )


async def compile_wiki_page(db: AsyncSession, doc: Document, chunks: list[str]) -> WikiPage:
    """文档 ready 后，编译/更新一条 Wiki 知识页（LLM 优先，规则回退）。"""
    title = _strip_ext(doc.name)
    rule_type = DEPARTMENT_TO_TYPE.get(doc.department or "", "概念")

    # 默认规则结果
    summary = doc.summary or ""
    page_type = rule_type
    key_points: list[str] = chunks[:3]
    generated_by = "rule"

    # 尝试 LLM 编译，成功则覆盖
    llm_result = await _llm_compile_wiki(db, doc, chunks)
    if llm_result and isinstance(llm_result, dict):
        s = str(llm_result.get("summary") or "").strip()
        kps = llm_result.get("key_points")
        pt = str(llm_result.get("page_type") or "").strip()
        if s:
            summary = s
            generated_by = "llm"
        if isinstance(kps, list) and all(isinstance(x, str) for x in kps):
            key_points = [x.strip() for x in kps if x.strip()][:5] or key_points
            generated_by = "llm"
        if pt in {"概念", "系统", "手册", "策略"}:
            page_type = pt
            generated_by = "llm"

    content = "\n\n".join(chunks)

    existing = (
        await db.execute(
            select(WikiPage).where(WikiPage.source_document_id == doc.id)
        )
    ).scalar_one_or_none()

    if existing is not None:
        existing.title = title
        existing.summary = summary or None
        existing.page_type = page_type
        existing.department = doc.department
        existing.key_points = key_points
        existing.content = content
        existing.source_count = 1
        existing.generated_by = generated_by
        return existing

    page = WikiPage(
        title=title,
        summary=summary or None,
        page_type=page_type,
        department=doc.department,
        source_document_id=doc.id,
        key_points=key_points,
        content=content,
        source_count=1,
        generated_by=generated_by,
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


async def _ensure_edge(
    db: AsyncSession,
    source_key: str,
    target_key: str,
    relation: str,
    document_id: int | None = None,
) -> None:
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
        existing.document_id = document_id
        return
    db.add(
        GraphEdge(
            source_key=source_key,
            target_key=target_key,
            relation=relation,
            document_id=document_id,
        )
    )


async def _extract_graph_rule(db: AsyncSession, doc: Document) -> None:
    """规则抽取：topic / knowledge_page / doc_source 三类固定节点 + 包含/来源于 边。"""
    dept = doc.department or "未分类"
    title = _strip_ext(doc.name)
    topic_key = f"topic:{dept}"
    page_key = f"page:{doc.id}"
    source_key = f"source:{doc.id}"

    await _ensure_node(db, topic_key, dept, "topic", dept, None)
    await _ensure_node(db, page_key, title, "knowledge_page", dept, doc.id)
    await _ensure_node(db, source_key, title, "doc_source", dept, doc.id)

    await _ensure_edge(db, topic_key, page_key, "包含", doc.id)
    await _ensure_edge(db, page_key, source_key, "来源于", doc.id)


async def _extract_graph_llm(db: AsyncSession, doc: Document, chunks: list[str]) -> bool:
    """LLM 抽取实体/关系并落库；失败返回 False（由调用方回退规则）。"""
    result = await _llm_extract_graph(db, doc, chunks)
    if not result or not isinstance(result, dict):
        return False

    dept = doc.department or "未分类"
    page_key = f"page:{doc.id}"

    entities = result.get("entities")
    relations = result.get("relations")
    if not isinstance(entities, list) or not entities:
        return False

    name_to_key: dict[str, str] = {}
    # 先落实体节点（概念类实体 key=concept:{name}，其余映射到知识页/来源）
    for e in entities:
        if not isinstance(e, dict):
            continue
        name = str(e.get("name") or "").strip()
        if not name:
            continue
        etype = str(e.get("type") or "概念").strip() or "概念"
        cluster = str(e.get("cluster") or "").strip() or dept
        node_key = f"concept:{name}"
        name_to_key[name] = node_key
        await _ensure_node(db, node_key, name, "topic", cluster, doc.id)

    # 建立 page → 实体的「包含」关系，保证实体挂在知识页下
    for node_key in set(name_to_key.values()):
        await _ensure_edge(db, page_key, node_key, "包含", doc.id)

    # 落关系边（证据溯源：标注来源文档）
    if isinstance(relations, list):
        for r in relations:
            if not isinstance(r, dict):
                continue
            src = name_to_key.get(str(r.get("source") or "").strip())
            tgt = name_to_key.get(str(r.get("target") or "").strip())
            rel = str(r.get("relation") or "").strip() or "相关"
            if src and tgt and src != tgt:
                await _ensure_edge(db, src, tgt, rel, doc.id)

    return True


async def extract_graph(db: AsyncSession, doc: Document, chunks: list[str]) -> None:
    """文档 ready 后抽取图谱：LLM 优先，失败回退规则抽取。"""
    # 规则节点/边作为基底始终存在（保证知识页/来源/主题结构完整）
    await _extract_graph_rule(db, doc)
    # LLM 补充概念实体与关系（失败静默回退）
    try:
        await _extract_graph_llm(db, doc, chunks)
    except Exception:  # noqa: BLE001 任何 LLM 异常都不应中断索引
        pass
