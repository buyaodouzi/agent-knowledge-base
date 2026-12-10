"""app/api/v1/skills.py —— Skill 管理接口（异步）。

支持两种 Skill：
- code（可执行 Python）：包内需有入口文件 main.py / entry.py，run(**params) 契约
- prompt（SKILL.md 指令型）：包内只有 SKILL.md，助手平台作为「加载指令」的工具暴露

上传：multipart 收 .py（单文件）或 .zip（包，可含 requirements.txt / SKILL.md）
发布：安装依赖（若有 requirements.txt）+ 冒烟测试（code 类型真实执行一次）
调用：POST /skills/{id}/invoke 子进程执行入口文件（含超时），回传 stdout
"""
from __future__ import annotations

import asyncio
import io
import json
import os
import signal
import sys
import zipfile
from pathlib import Path

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_admin_user, require_permission
from app.core.config import settings
from app.db.session import get_db
from app.models import Skill, UserLogin
from app.schemas.admin import SkillInvokeRequest, SkillInvokeResponse, SkillOut

router = APIRouter()

ALLOWED_EXT = {"py", "zip"}
INVOKE_TIMEOUT = 10.0  # 秒，执行超时（配合资源上限 + 输出上限构成沙箱）
PIP_TIMEOUT = 300.0  # 秒，依赖安装超时（PyPI 偶发慢，放宽）

# 沙箱资源上限（Linux 生效；Windows 无 resource 模块则降级为仅超时 + 输出上限）
_SKILL_MAX_OUTPUT = 64 * 1024  # 64KB 输出上限，防恶意 skill 打印超大内容撑爆内存
_SKILL_MAX_MEMORY = 512 * 1024 * 1024  # 512MB 虚拟内存
_SKILL_MAX_CPU = 15  # 15s CPU 时间（略高于墙钟超时，给正常 skill 留余量）
_SKILL_MAX_NPROC = 64  # 64 进程，防 fork bomb
_SKILL_MAX_NOFILE = 256  # 256 文件描述符

try:
    import resource as _resource
except ImportError:  # Windows 无 resource 模块
    _resource = None


def _sandbox_preexec() -> None:
    """子进程 exec 前收紧资源上限（仅 Linux）。

    只调用 resource.setrlimit（异步信号安全、不触发 malloc），
    配合 subprocess 的 start_new_session 使用，避免与线程竞争死锁。
    """
    if _resource is None:
        return
    try:
        _resource.setrlimit(_resource.RLIMIT_AS, (_SKILL_MAX_MEMORY, _SKILL_MAX_MEMORY))
        _resource.setrlimit(_resource.RLIMIT_CPU, (_SKILL_MAX_CPU, _SKILL_MAX_CPU + 2))
        _resource.setrlimit(_resource.RLIMIT_NOFILE, (_SKILL_MAX_NOFILE, _SKILL_MAX_NOFILE))
        _resource.setrlimit(_resource.RLIMIT_NPROC, (_SKILL_MAX_NPROC, _SKILL_MAX_NPROC))
        _resource.setrlimit(_resource.RLIMIT_CORE, (0, 0))
    except (ValueError, OSError):
        pass


async def _read_capped(stream: asyncio.StreamReader | None, cap: int) -> bytes:
    """受限读取子进程输出：保留前 cap 字节，继续排空剩余避免管道写满阻塞。"""
    if stream is None:
        return b""
    chunks: list[bytes] = []
    kept = 0
    while True:
        chunk = await stream.read(65536)
        if not chunk:
            break
        if kept < cap:
            chunks.append(chunk[: cap - kept])
            kept += len(chunk)
    return b"".join(chunks)


def _kill_group(proc: asyncio.subprocess.Process) -> None:
    """超时后杀整个进程组（start_new_session 使子进程自成 pgid=pid）。"""
    try:
        os.killpg(proc.pid, signal.SIGKILL)
    except (ProcessLookupError, PermissionError, OSError):
        pass
    try:
        proc.kill()
    except Exception:
        pass


def _parse_json_object(raw: str | None, field: str) -> dict | None:
    """校验 raw 是合法 JSON 对象，返回 dict 或 None。"""
    if raw is None or not raw.strip():
        return None
    try:
        data = json.loads(raw)
    except ValueError as exc:
        raise HTTPException(400, f"{field} 不是合法 JSON：{exc}") from exc
    if not isinstance(data, dict):
        raise HTTPException(400, f"{field} 必须是 JSON 对象")
    return data


def _check_expect(result: str, expect: dict) -> bool:
    """按 expect 断言冒烟结果。type：equals（全等）/ contains（默认，包含）。"""
    etype = expect.get("type", "contains")
    value = expect.get("value")
    if value is None:
        return True
    if etype == "equals":
        return result == str(value)
    return str(value) in result


def _safe_extract(data: bytes, dest: Path) -> None:
    """安全解压 zip：拒绝绝对路径与 ..（zip-slip 防护）。"""
    with zipfile.ZipFile(io.BytesIO(data)) as zf:
        dest_root = dest.resolve()
        for info in zf.infolist():
            name = info.filename
            if name.startswith("/") or ".." in name.split("/"):
                raise HTTPException(400, f"zip 含非法路径：{name}")
            target = (dest / name).resolve()
            if not str(target).startswith(str(dest_root)):
                raise HTTPException(400, f"zip 路径越界：{name}")
            if info.is_dir():
                target.mkdir(parents=True, exist_ok=True)
            else:
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(zf.read(info))


def _read_instructions(skill: Skill) -> str | None:
    """读取包目录下的 SKILL.md（若存在），用于指令型/带文档的 code 型。"""
    if not skill.storage_path:
        return None
    md = settings.storage_path / skill.storage_path / "SKILL.md"
    if md.exists():
        return md.read_text(encoding="utf-8", errors="replace").lstrip("\ufeff")
    return None


def _to_out(skill: Skill) -> SkillOut:
    out = SkillOut.model_validate(skill)
    out.instructions = _read_instructions(skill)
    return out


async def _install_deps(req_file: Path, target_dir: Path) -> tuple[bool, str]:
    """pip install -r requirements.txt --target <skill>/deps。

    依赖装进 skill 自己的目录（在持久化卷里），既持久（容器重建不丢）又按 skill 隔离，
    避免污染全局环境。执行时通过 PYTHONPATH 注入。
    """
    target_dir.mkdir(parents=True, exist_ok=True)
    proc = await asyncio.create_subprocess_exec(
        sys.executable, "-m", "pip", "install", "--timeout", "60", "--retries", "3",
        "-r", str(req_file), "--target", str(target_dir),
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
        start_new_session=True,
        preexec_fn=_sandbox_preexec,
    )
    try:
        stdout, stderr = await asyncio.wait_for(
            asyncio.gather(
                _read_capped(proc.stdout, _SKILL_MAX_OUTPUT * 4),
                _read_capped(proc.stderr, _SKILL_MAX_OUTPUT * 4),
            ),
            timeout=PIP_TIMEOUT,
        )
    except asyncio.TimeoutError:
        _kill_group(proc)
        return False, f"依赖安装超时（>{PIP_TIMEOUT:.0f}s）"
    if proc.returncode != 0:
        return False, stderr.decode(errors="replace")[-500:]
    return True, stdout.decode(errors="replace")[-200:]


async def _execute_skill(skill: Skill, params: dict) -> SkillInvokeResponse:
    """在子进程里执行 skill 的入口文件 run()，回传 stdout。

    约定：入口文件主入口从 stdin 读 JSON 参数、调用 run(**params)、print 结果。
    依赖通过 PYTHONPATH 注入（skill 目录下的 deps/）。
    """
    pkg_dir = settings.storage_path / skill.storage_path
    entry = pkg_dir / (skill.entry_file or "main.py")
    deps_dir = pkg_dir / "deps"
    env = dict(os.environ)
    existing = env.get("PYTHONPATH", "")
    env["PYTHONPATH"] = str(deps_dir) + (os.pathsep + existing if existing else "")
    proc = await asyncio.create_subprocess_exec(
        sys.executable,
        str(entry),
        stdin=asyncio.subprocess.PIPE,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
        cwd=str(pkg_dir),
        env=env,
        start_new_session=True,
        preexec_fn=_sandbox_preexec,
    )
    try:
        if proc.stdin is not None:
            try:
                proc.stdin.write(json.dumps(params).encode("utf-8"))
                await proc.stdin.drain()
            except OSError:
                pass  # 子进程提前退出，写 stdin 失败则忽略
            try:
                proc.stdin.close()
            except Exception:
                pass
        stdout, stderr = await asyncio.wait_for(
            asyncio.gather(
                _read_capped(proc.stdout, _SKILL_MAX_OUTPUT),
                _read_capped(proc.stderr, _SKILL_MAX_OUTPUT),
            ),
            timeout=INVOKE_TIMEOUT,
        )
    except asyncio.TimeoutError:
        _kill_group(proc)
        return SkillInvokeResponse(ok=False, error=f"执行超时（>{INVOKE_TIMEOUT:.0f}s）")

    if proc.returncode != 0:
        return SkillInvokeResponse(ok=False, error=stderr.decode(errors="replace")[:500])

    return SkillInvokeResponse(ok=True, result=stdout.decode("utf-8", errors="replace").strip())


@router.get("", response_model=list[SkillOut])
async def list_skills(
    db: AsyncSession = Depends(get_db),
    current_user: UserLogin = Depends(get_current_admin_user),
) -> list[SkillOut]:
    rows = (await db.execute(select(Skill).order_by(Skill.id))).scalars().all()
    return [_to_out(s) for s in rows]


@router.post("", response_model=SkillOut)
async def create_skill(
    file: UploadFile = File(...),
    name: str = Form(...),
    version: str = Form("1.0.0"),
    description: str | None = Form(None),
    parameters: str | None = Form(None),
    entrypoint: str = Form("run"),
    smoke_test: str | None = Form(None),
    db: AsyncSession = Depends(get_db),
    current_user: UserLogin = Depends(require_permission("perm_4")),
) -> SkillOut:
    name = name.strip()
    if not name:
        raise HTTPException(400, "Skill 名称不能为空")

    description = (description or "").strip()
    if not description:
        raise HTTPException(400, "简介不能为空")

    ext = Path(file.filename or "").suffix.lower().lstrip(".")
    if ext not in ALLOWED_EXT:
        raise HTTPException(400, "仅支持 .py 或 .zip 文件")

    params = _parse_json_object(parameters, "parameters")
    if params is None:
        raise HTTPException(400, "参数 Schema 不能为空")
    smoke = _parse_json_object(smoke_test, "smoke_test")
    if smoke is None:
        raise HTTPException(400, "冒烟测试不能为空")

    content = await file.read()
    if len(content) > settings.max_upload_mb * 1024 * 1024:
        raise HTTPException(413, f"文件超过大小限制（{settings.max_upload_mb}MB）")

    # 1. 先建记录拿 id
    skill = Skill(
        name=name,
        version=version or "1.0.0",
        description=description,
        parameters=params,
        entrypoint=entrypoint.strip() or "run",
        status="draft",
        uploader_id=current_user.id,
        smoke_test=smoke,
    )
    db.add(skill)
    await db.commit()
    await db.refresh(skill)

    # 2. 保存包：单 .py 存为 main.py；.zip 安全解压并识别类型
    pkg_dir = settings.storage_path / "skills" / str(skill.id)
    pkg_dir.mkdir(parents=True, exist_ok=True)

    if ext == "py":
        (pkg_dir / "main.py").write_bytes(content)
        skill_type, entry_file = "code", "main.py"
    else:
        _safe_extract(content, pkg_dir)
        if (pkg_dir / "main.py").exists():
            skill_type, entry_file = "code", "main.py"
        elif (pkg_dir / "entry.py").exists():
            skill_type, entry_file = "code", "entry.py"
        elif (pkg_dir / "SKILL.md").exists():
            skill_type, entry_file = "prompt", None
        else:
            raise HTTPException(400, "zip 需包含 main.py / entry.py 或 SKILL.md")

    skill.storage_path = f"skills/{skill.id}"
    skill.skill_type = skill_type
    skill.entry_file = entry_file
    await db.commit()

    return _to_out(skill)


@router.patch("/{skill_id}/publish", response_model=SkillOut)
async def publish_skill(
    skill_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: UserLogin = Depends(require_permission("perm_4")),
) -> SkillOut:
    skill = await db.get(Skill, skill_id)
    if skill is None:
        raise HTTPException(404, "Skill 不存在")
    if not skill.storage_path or not (settings.storage_path / skill.storage_path).is_dir():
        raise HTTPException(400, "Skill 包缺失，无法发布")

    pkg_dir = settings.storage_path / skill.storage_path

    if skill.skill_type == "prompt":
        # 指令型：仅要求 SKILL.md 存在
        if not (pkg_dir / "SKILL.md").exists():
            raise HTTPException(400, "指令型 Skill 缺少 SKILL.md")
    else:
        # 可执行型：先装依赖，再冒烟测试
        req = pkg_dir / "requirements.txt"
        if req.exists():
            ok, msg = await _install_deps(req, pkg_dir / "deps")
            if not ok:
                raise HTTPException(400, f"依赖安装失败：{msg}")
        smoke = skill.smoke_test
        params = smoke.get("params", {}) if isinstance(smoke, dict) else {}
        res = await _execute_skill(skill, params)
        if not res.ok:
            raise HTTPException(400, f"冒烟测试未通过：{res.error}")
        expect = smoke.get("expect") if isinstance(smoke, dict) else None
        if expect and res.result is not None and not _check_expect(res.result, expect):
            raise HTTPException(
                400,
                f"冒烟测试未通过：结果不符合预期（{expect.get('type', 'contains')} "
                f"「{expect.get('value')}」，实际「{res.result}」）",
            )

    skill.status = "published"
    await db.commit()
    return _to_out(skill)


@router.patch("/{skill_id}/uninstall", response_model=SkillOut)
async def uninstall_skill(
    skill_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: UserLogin = Depends(require_permission("perm_4")),
) -> SkillOut:
    skill = await db.get(Skill, skill_id)
    if skill is None:
        raise HTTPException(404, "Skill 不存在")
    skill.status = "uninstalled"
    await db.commit()
    return _to_out(skill)


@router.delete("/{skill_id}", status_code=204)
async def delete_skill(
    skill_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: UserLogin = Depends(require_permission("perm_4")),
) -> None:
    skill = await db.get(Skill, skill_id)
    if skill is None:
        raise HTTPException(404, "Skill 不存在")
    if skill.storage_path:
        import shutil

        p = settings.storage_path / skill.storage_path
        shutil.rmtree(p, ignore_errors=True)
    await db.delete(skill)
    await db.commit()


@router.post("/{skill_id}/invoke", response_model=SkillInvokeResponse)
async def invoke_skill(
    skill_id: int,
    payload: SkillInvokeRequest,
    db: AsyncSession = Depends(get_db),
    current_user: UserLogin = Depends(require_permission("perm_4")),
) -> SkillInvokeResponse:
    """在子进程里执行 code 型 skill 的入口文件，回传 stdout。"""
    skill = await db.get(Skill, skill_id)
    if skill is None:
        raise HTTPException(404, "Skill 不存在")
    if skill.status != "published":
        raise HTTPException(400, "仅已发布的 Skill 可调用")
    if skill.skill_type != "code":
        raise HTTPException(400, "指令型 Skill 无需执行，由助手平台直接加载其指令")
    if not skill.storage_path:
        raise HTTPException(400, "Skill 未上传实现文件")

    pkg_dir = settings.storage_path / skill.storage_path
    if not (pkg_dir / (skill.entry_file or "main.py")).exists():
        raise HTTPException(400, "Skill 入口文件缺失")

    return await _execute_skill(skill, payload.params)
