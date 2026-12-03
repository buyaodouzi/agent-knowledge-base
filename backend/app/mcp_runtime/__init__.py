"""app/mcp_runtime —— MCP 运行时宿主（模块）。

方案 A：作为 agent-kb 的一个模块运行（stdio 子进程由 agent-kb 拉起）。
预留方案 B：本模块只依赖 MCP SDK + 标准库，不 import agent-kb 的 settings/DB/Web，
通过「配置 dict」接口工作，未来可原样拆成独立容器。

职责：
- 连接已发布的 MCP 服务器（stdio 拉起子进程 / http 连接端点）
- 维护会话（懒加载、复用、失败重连）
- 提供 list_tools / call_tool 两个原语
"""
from .host import call_tool, close_session, list_tools

__all__ = ["list_tools", "call_tool", "close_session"]
