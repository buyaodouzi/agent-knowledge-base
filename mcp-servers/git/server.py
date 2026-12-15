"""Git MCP 服务器（代码审查 / 代码问答底座）。

通过 subprocess 调 git CLI，只暴露只读操作，不提供任何写/改命令。
read_file 走 `git show HEAD:<path>`，从 git 对象库读 blob，不碰工作区文件系统。

仓库路径从环境变量读取（MCP 注册时在 env 配置）：
    GIT_REPO_DIR    仓库绝对路径（必填）
    MCP_TRANSPORT   默认 stdio（也可 streamable-http）
    MCP_HOST        streamable-http 监听地址（默认 127.0.0.1）
    MCP_PORT        streamable-http 监听端口（默认 8000）

注意：运行环境需安装 git，且 GIT_REPO_DIR 指向已克隆的仓库。
"""
from __future__ import annotations

import os
import subprocess

from mcp.server.fastmcp import FastMCP

mcp = FastMCP(
    "git",
    host=os.getenv("MCP_HOST", "127.0.0.1"),
    port=int(os.getenv("MCP_PORT", "8000")),
)

_REPO = os.getenv("GIT_REPO_DIR", "")
_MAX_FILE_CHARS = 20000
_MAX_LOG = 50


def _repo() -> str:
    if not _REPO:
        raise RuntimeError("未配置 GIT_REPO_DIR（MCP 注册时在 env 里设置仓库绝对路径）")
    return _REPO


def _git(*args: str, timeout: int = 15) -> str:
    proc = subprocess.run(
        ["git", *args], cwd=_repo(), capture_output=True, text=True, timeout=timeout,
    )
    if proc.returncode != 0:
        raise RuntimeError(proc.stderr.strip() or f"git {' '.join(args)} 失败")
    return proc.stdout


def _cap(text: str) -> str:
    return text if len(text) <= _MAX_FILE_CHARS else text[:_MAX_FILE_CHARS] + "\n...(已截断)"


@mcp.tool()
def list_branches() -> str:
    """列出所有分支（本地 + 远程）。"""
    return _git("branch", "-a")


@mcp.tool()
def list_files(path: str = ".") -> str:
    """列出仓库中某目录（默认根目录）下的已跟踪文件。"""
    return _git("ls-files", "--", path)


@mcp.tool()
def read_file(path: str) -> str:
    """读取某个已提交文件的内容（按 HEAD 版本，最多返回前 20000 字符）。"""
    if not (path or "").strip():
        raise ValueError("文件路径不能为空")
    return _cap(_git("show", f"HEAD:{path}"))


@mcp.tool()
def git_log(max_count: int = 20) -> str:
    """查看最近提交历史（oneline，默认 20 条，最多 50 条）。"""
    n = max(1, min(int(max_count), _MAX_LOG))
    return _git("log", f"-{n}", "--oneline")


@mcp.tool()
def git_diff(commit: str = "HEAD") -> str:
    """查看某次提交（默认 HEAD）相对父提交的 diff（最多返回前 20000 字符）。"""
    return _cap(_git("show", commit, "--format=oneline", "--"))


@mcp.tool()
def search_code(keyword: str) -> str:
    """在已跟踪文件中按关键字搜索（返回「文件:行号:内容」）。"""
    if not (keyword or "").strip():
        raise ValueError("关键字不能为空")
    return _cap(_git("grep", "-n", "-e", keyword, "--"))


if __name__ == "__main__":
    mcp.run(transport=os.getenv("MCP_TRANSPORT", "stdio"))
