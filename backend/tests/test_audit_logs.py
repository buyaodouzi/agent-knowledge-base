"""test_audit_logs.py —— 审计日志查询：日期解析 + 响应模型默认值 + 路由注册。"""
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from app.api.v1 import audit_logs
from app.api.v1.audit_logs import AuditLogOut, _parse_dt


def test_parse_dt_date_only_start():
    assert _parse_dt("2026-12-15") == datetime(2026, 12, 15, 0, 0, 0)


def test_parse_dt_date_only_end():
    assert _parse_dt("2026-12-15", end=True) == datetime(2026, 12, 15, 23, 59, 59)


def test_parse_dt_full_iso():
    assert _parse_dt("2026-12-15T10:30:00") == datetime(2026, 12, 15, 10, 30, 0)


def test_parse_dt_strips_whitespace():
    assert _parse_dt(" 2026-12-15 ") == datetime(2026, 12, 15, 0, 0, 0)


def test_audit_log_out_operator_name_default():
    out = AuditLogOut(
        id=1,
        operator_id=None,
        action="container.delete",
        target_user_id="42",
        detail=None,
        created_at=datetime(2026, 12, 15, 10, 0, 0),
    )
    assert out.operator_name == ""
    assert out.action == "container.delete"


def test_audit_logs_router_has_list_route():
    # audit_logs 子路由已定义列表端点（前缀 /audit-logs 由主 router 挂载）
    assert len(audit_logs.router.routes) >= 1
