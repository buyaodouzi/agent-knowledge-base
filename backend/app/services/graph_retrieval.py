"""app/services/graph_retrieval.py —— GraphRAG 图谱增强检索。

在纯向量/关键词检索之上，用「知识图谱」补充召回：把查询命中的实体（概念节点），
沿图谱边扩散到关联的知识页/来源文档，再取出这些文档的切片作为额外候选。

与向量检索互补的场景：用户问的是某个实体（如「向量数据库」），而知识库里该实体的
概念节点是通过 LLM 抽取建立的、文档切片里未必出现原词——图谱能按「实体→文档」的
结构化关系兜住这类召回。

设计原则：fail-open（图谱不可用/无命中时返回空列表），不阻断向量检索主链路。
"""
from __future__ import annotations

import re
from collections import deque

from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Chunk, Document, GraphEdge, GraphNode
from app.services import llm_client


# ---------- 实体归一化 / 别名 ----------

_FULLWIDTH_OFFSET = 0xFEE0


def _normalize_entity(s: str) -> str:
    """实体归一化：全角转半角、折叠空白、统一小写，让匹配对大小写/全半角不敏感。"""
    if not s:
        return ""
    out: list[str] = []
    for ch in s:
        code = ord(ch)
        if code == 0x3000:  # 全角空格 → 半角
            ch = " "
        elif 0xFF01 <= code <= 0xFF5E:  # 全角 ASCII 区 → 半角
            ch = chr(code - _FULLWIDTH_OFFSET)
        out.append(ch)
    return re.sub(r"\s+", " ", "".join(out)).strip().lower()


# 别名表：常见同义/缩写 → 规范实体名（只作召回增强，可继续扩充）
_ENTITY_ALIASES: dict[str, str] = {
    "ai": "人工智能",
    "artificial intelligence": "人工智能",
    "llm": "大语言模型",
    "大模型": "大语言模型",
    "语言模型": "大语言模型",
    "ml": "机器学习",
    "machine learning": "机器学习",
    "矢量数据库": "向量数据库",
    "vector database": "向量数据库",
    "rag": "检索增强生成",
    "retrieval augmented generation": "检索增强生成",
    "nlp": "自然语言处理",
}


def _entity_spellings(label: str) -> set[str]:
    """实体的一组可匹配写法：规范名 + 别名（均规范化）。"""
    n = _normalize_entity(label)
    spellings = {n}
    for alias, canonical in _ENTITY_ALIASES.items():
        na = _normalize_entity(alias)
        nc = _normalize_entity(canonical)
        if n == na:
            spellings.add(nc)
        elif n == nc:
            spellings.add(na)
    return spellings


def _match_entity(query_norm: str, label: str) -> bool:
    """query（已规范化）是否命中实体。

    方向1：实体任一写法（规范名 + 别名）是 query 的子串；
    方向2：query 是实体「规范名」的子串——只对规范名生效，别名多为短缩写（ai/ml），
    若也做这方向，单字母 query 会误配。
    """
    for s in _entity_spellings(label):
        if s and s in query_norm:
            return True
    primary = _normalize_entity(label)
    return bool(primary and query_norm in primary)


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
    # 1. 概念实体匹配：实体 label（含别名）是 query 的子串，或 query 是实体名的子串。
    q_norm = _normalize_entity(q)
    rows = (
        await db.execute(
            select(GraphNode).where(GraphNode.node_key.like("concept:%"))
        )
    ).scalars().all()
    matched = [n for n in rows if n.label and _match_entity(q_norm, n.label)]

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


def _bfs_path(
    adj: dict[str, list[tuple[str, str]]],
    start: str,
    goal: str,
    max_hops: int,
) -> list[str] | None:
    """无向邻接表 BFS 找 start→goal 的最短路径（≤ max_hops 条边）。返回节点序列，无路径返回 None。"""
    if start == goal:
        return [start]
    queue: deque = deque([(start, [start])])
    visited = {start}
    while queue:
        node, path = queue.popleft()
        if len(path) - 1 >= max_hops:
            continue
        for nbr, _rel in adj.get(node, []):
            if nbr == goal:
                return path + [goal]
            if nbr not in visited:
                visited.add(nbr)
                queue.append((nbr, path + [nbr]))
    return None


def _describe_path(
    path: list[str],
    label_by_key: dict[str, str],
    adj: dict[str, list[tuple[str, str]]],
    kind: str,
    edge_dir: dict[tuple[str, str], str] | None = None,
) -> dict:
    """把节点路径转成关系描述 {source, target, relation, path, kind, description}。

    edge_dir 记录每条无向边被遍历的方向（forward/reverse）：反向遍历时关系语义在文本
    后标注「（反向）」，避免把「A 使用 B」误说成「B 使用 A」。
    """
    labels = [label_by_key.get(k, k) for k in path]
    relations: list[str] = []
    for i in range(len(path) - 1):
        u, v = path[i], path[i + 1]
        rel = ""
        for nbr, r in adj.get(u, []):
            if nbr == v:
                rel = r
                break
        rel = rel or "相关"
        if edge_dir and edge_dir.get((u, v)) == "reverse":
            rel = f"{rel}（反向）"
        relations.append(rel)
    if len(labels) == 2:
        description = f"{labels[0]} 与 {labels[1]} 的关系：{relations[0]}"
    else:
        parts = [labels[0]]
        for rel, lbl in zip(relations, labels[1:]):
            parts.append(f"-[{rel}]-> {lbl}")
        description = " ".join(parts)
    return {
        "source": labels[0],
        "target": labels[-1],
        "relation": " / ".join(relations),
        "path": labels,
        "kind": kind,
        "description": description,
    }


async def retrieve_relationships(
    db: AsyncSession,
    query: str,
    max_paths: int = 3,
    max_hops: int = 2,
) -> list[dict]:
    """实体关系问答：从图谱中找 query 命中的两个实体之间的关系。

    与 retrieve_by_graph「按实体召回文档切片」互补——本函数回答「A 和 B 什么关系」：
    1. direct：concept→concept 直接关系边（1 跳）；
    2. path：concept 多跳路径（≤ max_hops 跳，A -[r1]-> X -[r2]-> B）；
    3. cooccur：两实体无关系边、但同属一个知识页（page -包含-> A/B），作共现回退。

    fail-open：query 命中实体 <2 / 图为空 / 异常 → []，不阻断向量检索主链路。
    """
    q = (query or "").strip()
    if not q:
        return []

    # 1. 概念实体匹配（含别名归一化，与 retrieve_by_graph 同口径）
    q_norm = _normalize_entity(q)
    concept_nodes = (
        await db.execute(select(GraphNode).where(GraphNode.node_key.like("concept:%")))
    ).scalars().all()
    matched = [n for n in concept_nodes if n.label and _match_entity(q_norm, n.label)]
    if len(matched) < 2:
        return []

    label_by_key = {n.node_key: n.label for n in concept_nodes}

    # 2. 载入所有触及概念节点的边（concept-concept 关系边 + page-concept 包含边）
    edges = (
        await db.execute(
            select(GraphEdge).where(
                or_(
                    GraphEdge.source_key.like("concept:%"),
                    GraphEdge.target_key.like("concept:%"),
                )
            )
        )
    ).scalars().all()

    concept_adj: dict[str, list[tuple[str, str]]] = {}  # concept-concept 无向邻接
    page_by_concept: dict[str, set[str]] = {}  # concept -> 所属 page 集合
    edge_doc: dict[tuple[str, str], int | None] = {}  # 无向边 -> 证据文档 ID
    edge_dir: dict[tuple[str, str], str] = {}  # 无向边 -> 遍历方向 forward/reverse

    for e in edges:
        s, t = e.source_key, e.target_key
        rel = getattr(e, "relation", None) or "相关"
        doc_id = getattr(e, "document_id", None)
        if s.startswith("concept:") and t.startswith("concept:"):
            concept_adj.setdefault(s, []).append((t, rel))
            concept_adj.setdefault(t, []).append((s, rel))
            edge_doc[(s, t)] = doc_id
            edge_doc[(t, s)] = doc_id
            edge_dir[(s, t)] = "forward"
            edge_dir[(t, s)] = "reverse"
        elif s.startswith("page:") and t.startswith("concept:"):
            page_by_concept.setdefault(t, set()).add(s)
        elif t.startswith("page:") and s.startswith("concept:"):
            page_by_concept.setdefault(s, set()).add(t)

    results: list[dict] = []
    evidence_ids: list[set[int]] = []
    seen_pairs: set[tuple[str, str]] = set()

    for i in range(len(matched)):
        for j in range(i + 1, len(matched)):
            a, b = matched[i], matched[j]
            pair = tuple(sorted((a.node_key, b.node_key)))
            if pair in seen_pairs:
                continue
            seen_pairs.add(pair)

            # 1/2. 概念路径（直接边 1 跳 / 多跳 ≤ max_hops）
            path = _bfs_path(concept_adj, a.node_key, b.node_key, max_hops)
            if path:
                kind = "direct" if len(path) == 2 else "path"
                ev: set[int] = set()
                for k in range(len(path) - 1):
                    d = edge_doc.get((path[k], path[k + 1]))
                    if d:
                        ev.add(d)
                results.append(_describe_path(path, label_by_key, concept_adj, kind, edge_dir))
                evidence_ids.append(ev)
                continue

            # 3. 共现回退：两实体同属一个知识页（证据 = 该知识页来源文档）
            common = page_by_concept.get(a.node_key, set()) & page_by_concept.get(b.node_key, set())
            if common:
                ev = set()
                for p in common:
                    if p.startswith("page:"):
                        try:
                            ev.add(int(p.split(":", 1)[1]))
                        except ValueError:
                            pass
                results.append(
                    {
                        "source": a.label,
                        "target": b.label,
                        "relation": "同属知识页",
                        "path": [a.label, b.label],
                        "kind": "cooccur",
                        "description": f"{a.label} 与 {b.label} 同属同一知识页（共现，无直接关系边）",
                    }
                )
                evidence_ids.append(ev)

    # 证据溯源：一次性查证据文档名，逐条挂到关系结果
    all_ev: set[int] = set()
    for ev in evidence_ids:
        all_ev |= ev
    doc_names: dict[int, str] = {}
    if all_ev:
        rows = (
            await db.execute(select(Document).where(Document.id.in_(all_ev)))
        ).scalars().all()
        doc_names = {d.id: d.name for d in rows}
    for r, ev in zip(results, evidence_ids):
        r["evidence"] = [
            {"document_id": d, "document_name": doc_names.get(d, "")}
            for d in sorted(ev)
        ]

    # 路径加权：direct > path > cooccur；同级内路径越短 / 证据越多越靠前
    _kind_order = {"direct": 0, "path": 1, "cooccur": 2}
    results.sort(
        key=lambda r: (
            _kind_order.get(r.get("kind"), 3),
            len(r.get("path") or []),
            -len(r.get("evidence") or []),
        )
    )

    return results[:max_paths]


async def answer_relationships(
    db: AsyncSession,
    query: str,
    relationships: list[dict],
) -> str | None:
    """把结构化关系路径转成自然语言答案（LLM）。

    与 retrieve_relationships 返回的结构化 path 互补——本函数把 path 转成一句人话，
    直接可供下游对话模型引用。fail-open：无关系 / 无 LLM 配置 / LLM 失败 → None，
    调用方用 relationships 结构化字段兜底。

    prompt 只给关系路径，明确要求「不编造路径外关联」，避免幻觉。
    """
    if not relationships:
        return None

    cfg = await llm_client.resolve_chat_config(db)
    if cfg is None:
        return None

    lines = []
    for r in relationships:
        src = r.get("source", "")
        tgt = r.get("target", "")
        rel = r.get("relation", "相关")
        path = " -> ".join(r.get("path") or [src, tgt])
        ev = r.get("evidence") or []
        ev_str = "、".join(e.get("document_name", "") for e in ev if e.get("document_name"))
        line = f"- {src} 与 {tgt}：{rel}（{path}）"
        if ev_str:
            line += f"；证据来源：{ev_str}"
        lines.append(line)

    prompt = (
        "你是知识图谱问答助手。用户询问两个实体之间的关系，"
        "下面是从知识图谱中检索到的关系路径及证据来源文档。"
        "请用一句自然的中文回答它们之间的关系，"
        "只依据给定路径作答，不要编造路径中不存在的关联；"
        "若提供了证据来源，可在回答末尾用「（来源：xxx）」注明，不要输出多余解释。\n\n"
        f"用户问题：{query}\n\n"
        "关系路径：\n" + "\n".join(lines)
    )
    return await llm_client.chat(
        [{"role": "user", "content": prompt}],
        cfg=cfg,
        temperature=0.1,
        max_tokens=200,
    )


# ---------- 方向语义多跳推理（有向邻接表 + 可传递边剪枝 + 上游/下游查询） ----------

# 不可传递的关系（结构边/弱相关）：多跳链中出现时剪枝，避免把结构边当语义边链式推理。
# 其余语义边（依赖/使用/影响/调用/基于/实现…）默认可传递。
_NON_TRANSITIVE_RELATIONS = {"包含", "来源于", "相关", "同属知识页"}


def _is_transitive(rel: str | None) -> bool:
    """关系是否可沿方向链式传递。「包含/来源于/相关」等结构或弱边不可传递；空关系亦视为弱边。"""
    r = (rel or "").strip()
    return bool(r) and r not in _NON_TRANSITIVE_RELATIONS


def _reachable_directed(
    adj: dict[str, list[tuple[str, str, int | None]]],
    start: str,
    max_hops: int,
) -> list[tuple[str, int, list[str], list[str], list[int]]]:
    """有向 BFS：求 start 沿 adj 可达的实体（只走可传递边）。

    adj[node] = [(next, relation, document_id), ...]，是「起点→终点」有向邻接。
    返回 [(target_key, hops, path_keys, relations, doc_ids), ...]，不包含 start 自身；
    每个节点只保留首次（最短 hop）路径，visited 防环。
    """
    out: list[tuple[str, int, list[str], list[str], list[int]]] = []
    visited = {start}
    queue: deque = deque([(start, 0, [start], [], [])])
    while queue:
        node, hops, path, rels, docs = queue.popleft()
        if hops >= max_hops:
            continue
        for nbr, rel, doc_id in adj.get(node, []):
            if not _is_transitive(rel):
                continue
            if nbr in visited:
                continue
            visited.add(nbr)
            np = path + [nbr]
            nr = rels + [rel]
            nd = docs + ([doc_id] if doc_id else [])
            out.append((nbr, hops + 1, np, nr, nd))
            queue.append((nbr, hops + 1, np, nr, nd))
    return out


async def reason_relations(
    db: AsyncSession,
    query: str,
    direction: str = "auto",
    max_hops: int = 3,
    max_results: int = 10,
) -> list[dict]:
    """方向语义多跳推理：求 query 命中的实体沿关系边的上游（依赖链）/下游（影响链）。

    与 retrieve_relationships「A 和 B 什么关系」互补——本函数回答有方向的问题：
    - downstream：沿正向边（source→target）递归，求「X 影响/依赖哪些下游」；
    - upstream：沿反向边（target←source）递归，求「X 依赖哪些上游」。
    只走 concept→concept 的可传递边（_is_transitive 剪枝 包含/来源于/相关 结构边）。

    direction: "auto"（默认，按 query 关键词猜）/ "upstream" / "downstream"。
    返回 [{source, target, direction, hops, relation, path, evidence}]；无命中返回 []（fail-open）。
    """
    q = (query or "").strip()
    if not q:
        return []

    if direction == "auto":
        direction = (
            "upstream"
            if any(k in q for k in ("上游", "依赖", "被谁", "前置", "被哪些"))
            else "downstream"
        )

    q_norm = _normalize_entity(q)
    concept_nodes = (
        await db.execute(select(GraphNode).where(GraphNode.node_key.like("concept:%")))
    ).scalars().all()
    matched = [n for n in concept_nodes if n.label and _match_entity(q_norm, n.label)]
    if not matched:
        return []

    label_by_key = {n.node_key: n.label for n in concept_nodes}

    # 只载入 concept→concept 边；分正向（source→target）/反向（target←source）两个邻接
    edges = (
        await db.execute(
            select(GraphEdge).where(
                or_(
                    GraphEdge.source_key.like("concept:%"),
                    GraphEdge.target_key.like("concept:%"),
                )
            )
        )
    ).scalars().all()

    fwd: dict[str, list[tuple[str, str, int | None]]] = {}
    rev: dict[str, list[tuple[str, str, int | None]]] = {}
    for e in edges:
        s, t = e.source_key, e.target_key
        if not (s.startswith("concept:") and t.startswith("concept:")):
            continue
        rel = getattr(e, "relation", None) or "相关"
        doc_id = getattr(e, "document_id", None)
        fwd.setdefault(s, []).append((t, rel, doc_id))
        rev.setdefault(t, []).append((s, rel, doc_id))

    adj = fwd if direction == "downstream" else rev

    # 收集所有命中实体的可达结果，按 (hops, 路径长, 起始实体名) 排序后按 target 去重取最短
    candidates: list[tuple[str, str, int, list[str], list[str], list[int]]] = []
    for n in matched:
        for target, hops, path, rels, docs in _reachable_directed(adj, n.node_key, max_hops):
            candidates.append((n.label, target, hops, path, rels, docs))

    if not candidates:
        return []

    candidates.sort(key=lambda c: (c[2], len(c[3]), c[0]))
    best: dict[str, tuple] = {}
    for c in candidates:
        if c[1] not in best:
            best[c[1]] = c
    ordered = sorted(best.values(), key=lambda c: (c[2], len(c[3]), c[0]))[:max_results]

    results: list[dict] = []
    evidence_ids: list[list[int]] = []
    for src_label, target_key, hops, path_keys, rels, docs in ordered:
        results.append(
            {
                "source": src_label,
                "target": label_by_key.get(target_key, target_key),
                "direction": direction,
                "hops": hops,
                "relation": " -> ".join(rels),
                "path": [label_by_key.get(k, k) for k in path_keys],
            }
        )
        evidence_ids.append(docs)

    # 证据溯源：一次性查证据文档名
    all_ev: set[int] = set()
    for docs in evidence_ids:
        all_ev |= set(docs)
    doc_names: dict[int, str] = {}
    if all_ev:
        rows = (
            await db.execute(select(Document).where(Document.id.in_(all_ev)))
        ).scalars().all()
        doc_names = {d.id: d.name for d in rows}
    for r, docs in zip(results, evidence_ids):
        r["evidence"] = [
            {"document_id": d, "document_name": doc_names.get(d, "")}
            for d in sorted(docs)
        ]

    return results
