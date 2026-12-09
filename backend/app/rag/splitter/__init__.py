"""app/rag/splitter/__init__.py —— 切片策略集合。"""
from app.rag.splitter.parent_group import group_children_into_parents
from app.rag.splitter.recursive_splitter import split_text
from app.rag.splitter.semantic_splitter import split_text_semantic

__all__ = ["group_children_into_parents", "split_text", "split_text_semantic"]
