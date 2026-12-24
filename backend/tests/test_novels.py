"""test_novels.py —— 小说台账：5 张表注册 + 路由挂载 + 响应模型字段。"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from app.api.v1 import novels
from app.api.v1.novels import NovelChapterOut, NovelProjectOut
from app.db.base import Base


def test_five_tables_registered():
    for t in (
        "novel_project",
        "novel_character",
        "novel_fact",
        "novel_foreshadow",
        "novel_chapter",
    ):
        assert t in Base.metadata.tables, f"表 {t} 未注册"


def test_router_has_endpoints():
    paths = {r.path for r in novels.router.routes}
    assert "" in paths  # 项目列表/创建
    assert "/{project_id}" in paths  # 项目详情/更新/删除
    assert "/{project_id}/ledgers" in paths
    assert "/{project_id}/characters" in paths
    assert "/{project_id}/characters/{cid}" in paths
    assert "/{project_id}/facts" in paths
    assert "/{project_id}/foreshadows" in paths
    assert "/{project_id}/foreshadows/{fsid}" in paths
    assert "/{project_id}/chapters" in paths
    assert "/{project_id}/chapters/{no}" in paths


def test_project_out_fields():
    fields = set(NovelProjectOut.model_fields)
    assert {
        "id", "name", "genre", "style_anchor", "outline",
        "current_stage", "current_chapter", "status", "created_at", "updated_at",
    }.issubset(fields)


def test_chapter_out_fields():
    fields = set(NovelChapterOut.model_fields)
    assert {
        "id", "project_id", "chapter_no", "title", "content",
        "summary", "tokens", "status", "created_at", "updated_at",
    }.issubset(fields)
