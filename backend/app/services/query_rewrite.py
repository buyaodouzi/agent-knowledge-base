"""app/services/query_rewrite.py —— 查询增强：LLM 查询改写 + HyDE 假设文档嵌入。

两个 RAG 检索增强技术，用于弥补「用户口语 query 与文档书面表达」之间的语义鸿沟：

- rewrite_query(db, query)：把用户查询改写成 2~3 个更利于检索的查询
  （同义改写 / 补充关键词 / 去口语化），检索时多路召回再融合，提升召回率。
- hyde_document(db, query)：让 LLM 先「假设」一篇能回答该问题的文档片段，
  用这篇假设文档的向量去检索（Hypothetical Document Embeddings），
  因为「答案的表述」比「问题的表述」更接近知识库里的真实文档。

设计原则：二者都是「锦上添花」的可选增强，任何 LLM 异常都必须 fail-open
（改写失败回退原 query、HyDE 失败返回 None），绝不拖垮检索主链路。
"""
from __future__ import annotations

from sqlalchemy.ext.asyncio import AsyncSession

from app.services import llm_client


async def rewrite_query(db: AsyncSession, query: str) -> list[str]:
    """LLM 把查询改写成多个检索查询；失败返回 [原 query]（fail-open）。

    返回的列表首项一定是原 query（保证原始语义不丢），后跟 2~3 条改写。
    """
    cfg = await llm_client.resolve_chat_config(db)
    if cfg is None:
        return [query]
    prompt = (
        "你是检索查询改写器。请把下面的用户问题改写成 2~3 个更适合向量检索的查询，"
        "要求：同义改写、补充可能的关键词、去除口语化、保持原意不变。\n"
        "每行输出一个查询，不要编号，不要解释，最多 3 行。\n\n"
        f"用户问题：{query}"
    )
    content = await llm_client.chat(
        [{"role": "user", "content": prompt}],
        cfg=cfg,
        temperature=0.1,
        max_tokens=200,
    )
    if not content:
        return [query]
    rewritten = [line.strip() for line in content.splitlines() if line.strip()]
    # 去重、去空、截断到 3 条，且保证原 query 在首位
    result: list[str] = [query]
    for q in rewritten:
        if q != query and q not in result:
            result.append(q)
        if len(result) >= 3:
            break
    return result


async def hyde_document(db: AsyncSession, query: str) -> str | None:
    """LLM 生成假设文档片段（HyDE）；失败返回 None（调用方回退原 query 向量）。"""
    cfg = await llm_client.resolve_chat_config(db)
    if cfg is None:
        return None
    prompt = (
        "请写一段能回答下面问题的文档片段（100~200 字），用正式、书面、知识库文档的口吻，"
        "内容可以是通用知识或合理推断。只输出文档片段本身，不要解释。\n\n"
        f"问题：{query}"
    )
    content = await llm_client.chat(
        [{"role": "user", "content": prompt}],
        cfg=cfg,
        temperature=0.3,
        max_tokens=400,
    )
    return content or None
